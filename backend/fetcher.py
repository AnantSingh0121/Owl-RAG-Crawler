import asyncio
import requests
from typing import Optional
import logging
from urllib.parse import urlparse, urljoin
from robotexclusionrulesparser import RobotExclusionRulesParser

logger = logging.getLogger(__name__)

class Fetcher:
    def __init__(self, politeness: str = "medium"):
        self.politeness = politeness
        self.delay_map = {"low": 0.1, "medium": 0.5, "high": 1.0}
        self.delay = self.delay_map.get(politeness, 0.5)
        self.robots_cache = {}
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'OwlBot/1.0 (Local RAG crawler)'
        })
    
    def _get_robots_parser(self, base_url: str) -> RobotExclusionRulesParser:
        parsed = urlparse(base_url)
        domain = f"{parsed.scheme}://{parsed.netloc}"
        
        if domain not in self.robots_cache:
            robots_url = urljoin(domain, '/robots.txt')
            parser = RobotExclusionRulesParser()
            try:
                response = self.session.get(robots_url, timeout=10)
                if response.status_code == 200:
                    parser.parse(response.text)
                    logger.info(f"Loaded robots.txt from {robots_url}")
            except Exception as e:
                logger.warning(f"Failed to fetch robots.txt from {robots_url}: {e}")
            self.robots_cache[domain] = parser  
        return self.robots_cache[domain]
    
    def _is_allowed(self, url: str) -> bool:
        try:
            parser = self._get_robots_parser(url)
            user_agent = self.session.headers.get('User-Agent', '*')
            return parser.is_allowed(user_agent, url)
        except Exception as e:
            logger.warning(f"Error checking robots.txt for {url}: {e}")
            return True
    
    async def fetch(self, url: str) -> Optional[str]:
        try:
            if not self._is_allowed(url):
                logger.info(f"URL disallowed by robots.txt: {url}")
                return None
            
            await asyncio.sleep(self.delay)
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.session.get(
                    url,
                    timeout=30,
                    allow_redirects=True,
                    headers={'Accept': 'text/html,application/xhtml+xml'}
                )
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to fetch {url}: HTTP {response.status_code}")
                return None
            
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                logger.info(f"Skipping non-HTML content: {url} ({content_type})")
                return None
            
            logger.info(f"Successfully fetched {url}")
            return response.text
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching {url}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error fetching {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching {url}: {e}")
            return None