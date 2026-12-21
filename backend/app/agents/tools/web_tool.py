import asyncio
import logging
import re
from html.parser import HTMLParser
from typing import List, Dict, Any
from urllib.parse import urlparse, unquote
import httpx

logger = logging.getLogger(__name__)


class DDGLiteParser(HTMLParser):
    """Clean HTML parser for DuckDuckGo Lite search results."""

    def __init__(self):
        super().__init__()
        self.results: List[Dict[str, str]] = []
        self._current_link: str = ""
        self._current_title: str = ""
        self._current_snippet: str = ""
        self._in_result_link = False
        self._in_snippet = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        tag_lower = tag.lower()

        if tag_lower == "a" and "result-link" in attrs_dict.get("class", ""):
            self._in_result_link = True
            raw_href = attrs_dict.get("href", "")
            # Unescape or unwrap DDG redirect if present
            if "uddg=" in raw_href:
                match = re.search(r"uddg=([^&]+)", raw_href)
                if match:
                    raw_href = unquote(match.group(1))
            self._current_link = raw_href
            self._current_title = ""

        elif tag_lower == "td" and "result-snippet" in attrs_dict.get("class", ""):
            self._in_snippet = True
            self._current_snippet = ""

    def handle_endtag(self, tag):
        tag_lower = tag.lower()
        if tag_lower == "a" and self._in_result_link:
            self._in_result_link = False

        elif tag_lower == "td" and self._in_snippet:
            self._in_snippet = False
            # When snippet ends, if we have a valid link, bundle the result
            if self._current_link and self._current_title:
                domain = urlparse(self._current_link).netloc.replace("www.", "")
                self.results.append({
                    "title": self._current_title.strip(),
                    "domain": domain or "web",
                    "snippet": self._current_snippet.strip(),
                    "url": self._current_link
                })
                self._current_link = ""
                self._current_title = ""
                self._current_snippet = ""

    def handle_data(self, data):
        if self._in_result_link:
            self._current_title += data
        elif self._in_snippet:
            self._current_snippet += data


def _search_ddg_lite(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """Query DuckDuckGo Lite and parse real search results."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
        with httpx.Client(timeout=8.0, follow_redirects=True, headers=headers) as client:
            resp = client.post("https://lite.duckduckgo.com/lite/", data={"q": query})
            if resp.status_code == 200:
                parser = DDGLiteParser()
                parser.feed(resp.text)
                if parser.results:
                    return parser.results[:max_results]
    except Exception as exc:
        logger.warning(f"DDG Lite search failed for '{query}': {exc}")
    return []


def _search_ddg_api(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """Fallback search using DuckDuckGo Instant Answer API."""
    try:
        url = f"https://api.duckduckgo.com/?q={query}&format=json&no_html=1&skip_disambig=1"
        with httpx.Client(timeout=6.0, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                results = []
                
                # Check abstract
                abstract = data.get("AbstractText", "")
                abstract_url = data.get("AbstractURL", "")
                heading = data.get("Heading", query)
                if abstract and abstract_url:
                    results.append({
                        "title": heading,
                        "domain": urlparse(abstract_url).netloc.replace("www.", ""),
                        "snippet": abstract,
                        "url": abstract_url
                    })

                # Check RelatedTopics
                for item in data.get("RelatedTopics", []):
                    if len(results) >= max_results:
                        break
                    if isinstance(item, dict) and "FirstURL" in item and "Text" in item:
                        item_url = item.get("FirstURL", "")
                        item_text = item.get("Text", "")
                        if item_url and item_text:
                            domain = urlparse(item_url).netloc.replace("www.", "")
                            results.append({
                                "title": item_text.split(" - ")[0] if " - " in item_text else item_text[:60],
                                "domain": domain,
                                "snippet": item_text,
                                "url": item_url
                            })
                return results[:max_results]
    except Exception as exc:
        logger.warning(f"DDG API search failed for '{query}': {exc}")
    return []


def _search_web_sync(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """Synchronously search the web with multi-tier fallback."""
    clean_query = query.strip()
    if not clean_query:
        return []

    # 1. Primary: DuckDuckGo Lite
    results = _search_ddg_lite(clean_query, max_results=max_results)
    if results:
        return results

    # 2. Secondary: DuckDuckGo API
    results = _search_ddg_api(clean_query, max_results=max_results)
    if results:
        return results

    return []


async def search_web_resources(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """
    Search web resources, technical articles, and documentation dynamically for the given query.
    Runs asynchronously in a thread pool to avoid blocking FastAPI's event loop.
    Gracefully returns [] on network errors or timeouts.
    """
    if not query or not query.strip():
        return []
    try:
        return await asyncio.to_thread(_search_web_sync, query, max_results)
    except Exception as exc:
        logger.warning(f"Async web search wrapper failed: {exc}")
        return []
