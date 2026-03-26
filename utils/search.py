import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import quote
from readability import Document
import time

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
}

def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()

# ==============================
# WEATHER
# ==============================
def get_weather(city: str = None) -> str:
    if not city:
        city = "Dhaka"
    try:
        url = f"https://wttr.in/{city.replace(' ', '+')}?format=%C+%t+%w"
        res = requests.get(url, headers=HEADERS, timeout=8)
        if res.status_code == 200:
            return f"🌦 Weather in {city.title()}: {res.text.strip()}"
    except:
        pass
    return "Couldn't fetch weather right now. Try again later."

# ==============================
# DuckDuckGo Search (Base)
# ==============================
def _duckduckgo_search(query: str, num_results: int = 6) -> list:
    """Returns list of (title, snippet, link)"""
    try:
        url = f"https://html.duckduckgo.com/html/?q={quote(query)}"
        res = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")
        
        results = []
        for result in soup.select(".result")[:num_results]:
            title_tag = result.select_one(".result__title a")
            snippet_tag = result.select_one(".result__snippet")
            link_tag = result.select_one(".result__url")
            
            if title_tag and snippet_tag:
                title = clean_text(title_tag.get_text())
                snippet = clean_text(snippet_tag.get_text())
                link = link_tag.get_text(strip=True) if link_tag else ""
                results.append((title, snippet, link))
        return results
    except:
        return []

# ==============================
# Full Page Content Extraction (Improved)
# ==============================
def _fetch_full_content(url: str) -> str:
    """Extract clean main content from a webpage - deeper version"""
    try:
        if not url.startswith("http"):
            url = "https://" + url
        
        res = requests.get(url, headers=HEADERS, timeout=15)
        if res.status_code != 200:
            return ""
        
        doc = Document(res.text)
        summary_html = doc.summary()
        soup = BeautifulSoup(summary_html, "html.parser")
        
        paragraphs = soup.find_all("p")
        content = " ".join([p.get_text() for p in paragraphs if len(p.get_text().strip()) > 25])
        
        return clean_text(content)[:2000]   # Increased for more depth
    except:
        return ""

# ==============================
# MAIN SEARCH FUNCTION (Deepest Version)
# ==============================
def search_web(query: str, deep: bool = False) -> str:
    """Deep mode is now significantly stronger"""
    try:
        if not deep:
            # Normal fast mode
            results = _duckduckgo_search(query, num_results=7)
            formatted = [f"{title}\n{snippet}" for title, snippet, _ in results]
            return "\n\n".join(formatted) if formatted else "No useful results found."

        # ====================== DEEP MODE (Maximum Depth) ======================
        variant_queries = [
            query,
            f"{query} detailed explanation",
            f"{query} in depth analysis",
            f"{query} real world examples",
            f"{query} latest information 2026",
            f"{query} theory misconceptions applications"
        ]

        all_data = []
        seen_links = set()

        for q in variant_queries:
            search_results = _duckduckgo_search(q, num_results=6)
            
            for title, snippet, link in search_results:
                if not title or title in seen_links:
                    continue
                seen_links.add(title)
                
                # Add snippet
                all_data.append(f"**{title}**\n{snippet}")
                
                # Fetch full content from promising links
                if link:
                    full_content = _fetch_full_content(link)
                    if full_content and len(full_content) > 120:
                        all_data.append(f"Full content from {title}:\n{full_content}")
                    time.sleep(0.6)   # Small delay to be respectful to servers

        # Final cleaning & deduplication
        combined = "\n\n".join(all_data)
        unique_blocks = list(dict.fromkeys([block.strip() for block in combined.split("\n\n") if block.strip()]))
        
        final_text = "\n\n".join(unique_blocks[:16])   # More rich blocks

        return final_text.strip() if final_text else "Could not gather deep information."

    except Exception as e:
        print(f"[Search Error] {e}")
        return "Web search is temporarily unavailable. Please try again."