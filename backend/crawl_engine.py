import asyncio
import hashlib
from urllib.parse import urlparse, urljoin, urlunparse
from typing import Set, Optional, List
import logging
from datetime import datetime, timezone
from fetcher import Fetcher
from parser import HTMLParser
from chunker import TextChunker
from embedding_service import EmbeddingService
from crawl_utils import is_valid_content, safe_add_embedding

logger = logging.getLogger(__name__)

class CrawlEngine:
    def __init__(self, db, vector_store, job_id: str, start_url: str, scope: str,
                 max_depth: int, politeness: str, allowed_domains: Optional[List[str]] = None,
                 exclude_patterns: Optional[List[str]] = None):
        self.db = db
        self.vector_store = vector_store
        self.job_id = job_id
        self.start_url = start_url
        self.scope = scope
        self.max_depth = max_depth
        self.politeness = politeness
        self.allowed_domains = allowed_domains or []
        self.exclude_patterns = exclude_patterns or []
        
        self.fetcher = Fetcher(politeness)
        self.parser = HTMLParser()
        self.chunker = TextChunker()
        self.embedding_service = EmbeddingService()
        
        self.url_frontier = asyncio.Queue()
        self.visited_urls: Set[str] = set()
        self.url_hashes: Set[str] = set()
        self.is_running = False
        
        self.pages_crawled = 0
        self.pages_skipped = 0
        self.errors = 0
        
    def _canonicalize_url(self, url: str) -> str:
        parsed = urlparse(url)
        normalized = urlunparse((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip('/') or '/',
            parsed.params,
            parsed.query,
            ''
        ))
        return normalized
    
    def _url_hash(self, url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()
    
    def _should_crawl(self, url: str, depth: int) -> bool:
        if depth > self.max_depth:
            return False
        
        parsed_url = urlparse(url)
        parsed_start = urlparse(self.start_url)
        
        if self.scope == "page":
            return url == self.start_url
        elif self.scope == "subpath":
            return (parsed_url.netloc == parsed_start.netloc and
                    parsed_url.path.startswith(parsed_start.path))
        elif self.scope == "domain":
            return parsed_url.netloc == parsed_start.netloc
        
        return False
    
    def _extract_links(self, html: str, base_url: str) -> List[str]:
        links = self.parser.extract_links(html, base_url)
        canonical_links = []
        
        for link in links:
            try:
                absolute_url = urljoin(base_url, link)
                canonical_url = self._canonicalize_url(absolute_url)
                
                url_hash = self._url_hash(canonical_url)
                if url_hash in self.url_hashes:
                    continue
                
                if any(pattern in canonical_url for pattern in self.exclude_patterns):
                    continue
                
                canonical_links.append(canonical_url)
            except Exception as e:
                logger.warning(f"Failed to process link {link}: {e}")
        
        return canonical_links
    
    async def _process_page(self, url: str, depth: int):
        try:
            html_content = await self.fetcher.fetch(url)
            if not html_content:
                self.pages_skipped += 1
                await self._update_job_stats()
                return           
            parsed_data = self.parser.parse(html_content)
            
            if not parsed_data or not parsed_data.get('main_content'):
                self.pages_skipped += 1
                await self._update_job_stats()
                return
            content_hash = hashlib.sha256(
                parsed_data['main_content'].encode()
            ).hexdigest()
            existing = await self.db.pages.find_one(
                {"content_hash": content_hash},
                {"_id": 1}
            )
            
            if existing:
                logger.info(f"Duplicate content detected for {url}, skipping")
                self.pages_skipped += 1
                await self._update_job_stats()
                return
            page_doc = {
                "job_id": self.job_id,
                "url": url,
                "canonical_url": self._canonicalize_url(url),
                "title": parsed_data.get('title', ''),
                "content": parsed_data['main_content'],
                "content_hash": content_hash,
                "depth": depth,
                "last_crawled_at": datetime.now(timezone.utc).isoformat(),
                "status": "active"
            }
            
            result = await self.db.pages.insert_one(page_doc)
            page_id = str(result.inserted_id)
            chunks = self.chunker.chunk(parsed_data['main_content'])
            for idx, chunk_text in enumerate(chunks):
                embedding = await self.embedding_service.get_embedding(chunk_text)
                
                if embedding:
                    embedding_id = self.vector_store.add_embedding(
                        embedding=embedding,
                        metadata={
                            "job_id": self.job_id,
                            "page_id": page_id,
                            "url": url,
                            "title": parsed_data.get('title', ''),
                            "chunk_index": idx
                        }
                    )
                    
                    chunk_doc = {
                        "page_id": page_id,
                        "job_id": self.job_id,
                        "chunk_index": idx,
                        "text": chunk_text,
                        "embedding_id": embedding_id,
                        "url": url,
                        "title": parsed_data.get('title', '')
                    }
                    await self.db.chunks.insert_one(chunk_doc)
            
            self.pages_crawled += 1
            logger.info(f"Successfully processed {url} - {len(chunks)} chunks created")
            
            if depth < self.max_depth:
                links = self._extract_links(html_content, url)
                for link in links:
                    if self._should_crawl(link, depth + 1):
                        url_hash = self._url_hash(link)
                        if url_hash not in self.url_hashes:
                            self.url_hashes.add(url_hash)
                            await self.url_frontier.put((link, depth + 1))
            
            await self._update_job_stats()
            
        except Exception as e:
            logger.error(f"Error processing {url}: {e}")
            self.errors += 1
            await self._update_job_stats()
    
    async def _update_job_stats(self):
        await self.db.crawl_jobs.update_one(
            {"job_id": self.job_id},
            {"$set": {
                "pages_crawled": self.pages_crawled,
                "pages_queued": self.url_frontier.qsize(),
                "pages_skipped": self.pages_skipped,
                "errors": self.errors
            }}
        )
    
    async def run(self):
        self.is_running = True
        
        try:
            await self.db.crawl_jobs.update_one(
                {"job_id": self.job_id},
                {"$set": {"status": "running"}}
            )
            start_url_canonical = self._canonicalize_url(self.start_url)
            url_hash = self._url_hash(start_url_canonical)
            self.url_hashes.add(url_hash)
            await self.url_frontier.put((start_url_canonical, 0))
            while self.is_running and not self.url_frontier.empty():
                url, depth = await self.url_frontier.get()
                
                if url not in self.visited_urls:
                    self.visited_urls.add(url)
                    await self._process_page(url, depth)
            
            await self.db.crawl_jobs.update_one(
                {"job_id": self.job_id},
                {"$set": {
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            
            logger.info(f"Crawl job {self.job_id} completed. Pages: {self.pages_crawled}, Errors: {self.errors}")
            
        except Exception as e:
            logger.error(f"Crawl job {self.job_id} failed: {e}")
            await self.db.crawl_jobs.update_one(
                {"job_id": self.job_id},
                {"$set": {
                    "status": "failed",
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
    
    def stop(self):
        self.is_running = False
        logger.info(f"Crawl job {self.job_id} stopped by user")