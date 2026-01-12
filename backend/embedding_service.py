import asyncio
import requests
import os
import logging
from typing import Optional, List

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.api_key = os.environ.get('OPENROUTER_API_KEY')
        self.model = "google/gemini-embedding-001"
        self.api_url = "https://openrouter.ai/api/v1/embeddings"
    
    async def get_embedding(self, text: str) -> Optional[List[float]]:
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            
            payload = {
                "model": self.model,
                "input": text,
                "encoding_format": "float"
            }
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    self.api_url,
                    json=payload,
                    headers=headers,
                    timeout=30
                )
            )
            
            if response.status_code != 200:
                logger.error(f"Embedding API error: {response.status_code} - {response.text}")
                return None
            
            result = response.json()
            embedding = result['data'][0]['embedding']
            
            logger.info(f"Generated embedding with {len(embedding)} dimensions")
            return embedding
            
        except Exception as e:
            logger.error(f"Error getting embedding: {type(e).__name__} - {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return None