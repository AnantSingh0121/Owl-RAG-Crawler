import faiss
import numpy as np
import logging
from typing import List, Dict, Optional
import pickle
import os
from pathlib import Path

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self, dimension: int = 3072, index_path: str = "/app/backend/faiss_index"):
        self.dimension = dimension
        self.index_path = Path(index_path)
        self.index_file = self.index_path / "index.faiss"
        self.metadata_file = self.index_path / "metadata.pkl"
        self.index_path.mkdir(parents=True, exist_ok=True)
        if self.index_file.exists():
            self._load_index()
        else:
            self._create_index()
        
        logger.info(f"Vector store initialized with {self.index.ntotal} vectors")
    
    def _create_index(self):
        self.index = faiss.IndexFlatL2(self.dimension)
        self.metadata = []
        logger.info("Created new FAISS index")
    
    def _load_index(self):
        try:
            self.index = faiss.read_index(str(self.index_file))
            with open(self.metadata_file, 'rb') as f:
                self.metadata = pickle.load(f)
            logger.info(f"Loaded FAISS index with {self.index.ntotal} vectors")
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            self._create_index()
    
    def _save_index(self):
        try:
            faiss.write_index(self.index, str(self.index_file))
            with open(self.metadata_file, 'wb') as f:
                pickle.dump(self.metadata, f)
            logger.info("Saved FAISS index to disk")
        except Exception as e:
            logger.error(f"Error saving index: {e}")
    
    def add_embedding(self, embedding: List[float], metadata: Dict) -> str:
        try:
            vector = np.array([embedding], dtype=np.float32)
            
            if vector.shape[1] != self.dimension:
                logger.error(f"Dimension mismatch: expected {self.dimension}, got {vector.shape[1]}")
                return ""
            
            self.index.add(vector)
            
            embedding_id = f"emb_{self.index.ntotal - 1}"
            metadata['embedding_id'] = embedding_id
            self.metadata.append(metadata)
            
            if len(self.metadata) % 10 == 0:
                self._save_index()
            
            logger.info(f"Added embedding {embedding_id} successfully")
            return embedding_id
            
        except Exception as e:
            logger.error(f"Error adding embedding: {type(e).__name__} - {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return ""
    
    async def search(self, db, query: str, top_k: int = 5) -> List[Dict]:
        try:
            from embedding_service import EmbeddingService
            embedding_service = EmbeddingService()
            query_embedding = await embedding_service.get_embedding(query)
            
            if not query_embedding:
                return []
            query_vector = np.array([query_embedding], dtype=np.float32)
            distances, indices = self.index.search(query_vector, min(top_k, self.index.ntotal))
            results = []
            for idx, distance in zip(indices[0], distances[0]):
                if idx < len(self.metadata):
                    metadata = self.metadata[idx]
                    chunk = await db.chunks.find_one(
                        {"embedding_id": metadata['embedding_id']},
                        {"_id": 0}
                    )
                    
                    if chunk:
                        similarity_score = 1.0 / (1.0 + float(distance))
                        
                        results.append({
                            "page_url": metadata.get('url', ''),
                            "page_title": metadata.get('title', ''),
                            "chunk_text": chunk.get('text', ''),
                            "similarity_score": similarity_score,
                            "job_id": metadata.get('job_id', '')
                        })
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching vectors: {e}")
            return []
    
    def __del__(self):
        try:
            self._save_index()
        except:
            pass