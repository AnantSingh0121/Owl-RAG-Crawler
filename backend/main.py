from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal
import uuid
from datetime import datetime, timezone
import asyncio
from crawl_engine import CrawlEngine
from vector_store import VectorStore

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]
vector_store = VectorStore()
app = FastAPI()
api_router = APIRouter(prefix="/api")
active_crawls = {}
class CrawlJobCreate(BaseModel):
    url: str
    scope: Literal["page", "subpath", "domain"] = "page"
    max_depth: int = Field(default=2, ge=1, le=5)
    politeness: Literal["low", "medium", "high"] = "medium"
    allowed_domains: Optional[List[str]] = None
    exclude_patterns: Optional[List[str]] = None

class CrawlJobResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    job_id: str
    start_url: str
    scope: str
    max_depth: int
    status: str
    pages_crawled: int
    pages_queued: int
    pages_skipped: int
    errors: int
    created_at: str
    completed_at: Optional[str] = None

class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)

class SearchResult(BaseModel):
    page_url: str
    page_title: str
    chunk_text: str
    similarity_score: float
    job_id: str
@api_router.get("/")
async def root():
    return {"message": "Owl RAG Crawler API", "version": "1.0.0"}

@api_router.post("/crawl/start", response_model=CrawlJobResponse)
async def start_crawl(crawl_request: CrawlJobCreate, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    
    job_doc = {
        "job_id": job_id,
        "start_url": crawl_request.url,
        "scope": crawl_request.scope,
        "max_depth": crawl_request.max_depth,
        "politeness": crawl_request.politeness,
        "status": "queued",
        "pages_crawled": 0,
        "pages_queued": 1,
        "pages_skipped": 0,
        "errors": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
        "allowed_domains": crawl_request.allowed_domains or [],
        "exclude_patterns": crawl_request.exclude_patterns or []
    }
    
    await db.crawl_jobs.insert_one(job_doc)
    
    crawl_engine = CrawlEngine(
        db=db,
        vector_store=vector_store,
        job_id=job_id,
        start_url=crawl_request.url,
        scope=crawl_request.scope,
        max_depth=crawl_request.max_depth,
        politeness=crawl_request.politeness,
        allowed_domains=crawl_request.allowed_domains,
        exclude_patterns=crawl_request.exclude_patterns
    )
    
    active_crawls[job_id] = crawl_engine  
    background_tasks.add_task(crawl_engine.run)
    return CrawlJobResponse(**job_doc)

@api_router.get("/crawl/status/{job_id}", response_model=CrawlJobResponse)
async def get_crawl_status(job_id: str):
    job = await db.crawl_jobs.find_one({"job_id": job_id}, {"_id": 0})
    
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")
    
    return CrawlJobResponse(**job)

@api_router.post("/crawl/stop/{job_id}")
async def stop_crawl(job_id: str):
    if job_id in active_crawls:
        active_crawls[job_id].stop()
        del active_crawls[job_id]
        
        await db.crawl_jobs.update_one(
            {"job_id": job_id},
            {"$set": {
                "status": "stopped",
                "completed_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        return {"message": "Crawl stopped successfully", "job_id": job_id}
    raise HTTPException(status_code=404, detail="Active crawl job not found")

@api_router.get("/crawl/jobs", response_model=List[CrawlJobResponse])
async def list_crawl_jobs():
    jobs = await db.crawl_jobs.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [CrawlJobResponse(**job) for job in jobs]

@api_router.post("/search", response_model=List[SearchResult])
async def search(search_request: SearchRequest):
    try:
        results = await vector_store.search(
            db=db,
            query=search_request.query,
            top_k=search_request.top_k
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()