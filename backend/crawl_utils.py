import hashlib
import logging
from typing import Optional, List
from vector_store import VectorStore
from embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

MIN_CONTENT_LENGTH = 100  

async def is_valid_content(text: str, db, collection_name: str = "pages") -> bool:
    if not text or len(text.strip()) < MIN_CONTENT_LENGTH:
        logger.info(f"Skipping content: too short ({len(text or '')})")
        return False

    content_hash = hashlib.sha256(text.encode()).hexdigest()
    existing = await db[collection_name].find_one({"content_hash": content_hash})
    if existing:
        logger.info("Skipping content: duplicate detected")
        return False
    
    return True, content_hash

async def safe_add_embedding(vector_store: VectorStore, embedding_service: EmbeddingService, text: str, metadata: dict) -> Optional[str]:
    embedding = await embedding_service.get_embedding(text)
    if not embedding:
        logger.warning("Skipping chunk: embedding failed")
        return None
    
    if len(embedding) != vector_store.dimension:
        logger.error(f"Skipping chunk: embedding dimension mismatch. Expected {vector_store.dimension}, got {len(embedding)}")
        return None
    
    embedding_id = vector_store.add_embedding(embedding, metadata)
    return embedding_id
