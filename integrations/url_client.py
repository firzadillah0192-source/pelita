import requests
from bs4 import BeautifulSoup
import re

class UrlClient:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

    def fetch_content(self, url):
        """
        Fetch and parse content from a generic URL.
        Returns extracted text.
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove scripts and styles
            for script in soup(["script", "style"]):
                script.decompose()
                
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text
            
        except requests.exceptions.RequestException as e:
            if e.response and e.response.status_code in [401, 403]:
                raise PermissionError(f"Access denied to {url}. Please ensure the link is public or shared correctly.")
            elif e.response and e.response.status_code == 404:
                raise FileNotFoundError(f"Page not found at {url}. Please check the link.")
            else:
                raise ConnectionError(f"Failed to fetch content: {str(e)}")
