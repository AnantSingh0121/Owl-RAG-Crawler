from bs4 import BeautifulSoup
from typing import Dict, List, Optional
import logging
import re

logger = logging.getLogger(__name__)

class HTMLParser:
    def __init__(self):
        self.remove_tags = ['script', 'style', 'nav', 'footer', 'header', 'aside', 'form']
    
    def parse(self, html: str) -> Optional[Dict]:
        try:
            soup = BeautifulSoup(html, 'lxml')
            for tag in self.remove_tags:
                for element in soup.find_all(tag):
                    element.decompose()
            
            title = ''
            if soup.title:
                title = soup.title.string or ''
            elif soup.find('h1'):
                title = soup.find('h1').get_text(strip=True)
            
            main_content = None
            
            for selector in ['main', 'article', '[role="main"]', '.content', '#content']:
                if selector.startswith('.'):
                    main_content = soup.find(class_=selector[1:])
                elif selector.startswith('#'):
                    main_content = soup.find(id=selector[1:])
                elif selector.startswith('['):
                    main_content = soup.find(attrs={'role': 'main'})
                else:
                    main_content = soup.find(selector)
                
                if main_content:
                    break
            
            if not main_content:
                main_content = soup.find('body')
            
            if not main_content:
                logger.warning("No content found in HTML")
                return None
            
            text = main_content.get_text(separator=' ', strip=True)
            
            text = re.sub(r'\s+', ' ', text)
            text = text.strip()
            
            if len(text) < 100:
                logger.warning(f"Content too short: {len(text)} characters")
                return None
            
            return {
                'title': title.strip(),
                'main_content': text
            }
            
        except Exception as e:
            logger.error(f"Error parsing HTML: {e}")
            return None
    
    def extract_links(self, html: str, base_url: str) -> List[str]:
        try:
            soup = BeautifulSoup(html, 'lxml')
            links = []
            
            for a_tag in soup.find_all('a', href=True):
                href = a_tag['href']
                if href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
                    continue
                links.append(href)
            
            return links
            
        except Exception as e:
            logger.error(f"Error extracting links: {e}")
            return []