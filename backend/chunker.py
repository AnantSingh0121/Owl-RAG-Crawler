from typing import List
import logging

logger = logging.getLogger(__name__)

class TextChunker:
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk(self, text: str) -> List[str]:
        if not text:
            return []
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + self.chunk_size
            if end < text_length:
                search_start = max(start, end - 100)
                search_text = text[search_start:end + 100]
                
                for delimiter in ['. ', '! ', '? ', '.\n', '!\n', '?\n']:
                    last_pos = search_text.rfind(delimiter)
                    if last_pos != -1:
                        end = search_start + last_pos + len(delimiter)
                        break
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start = end - self.overlap if end < text_length else text_length
        
        logger.info(f"Created {len(chunks)} chunks from text of length {text_length}")
        return chunks