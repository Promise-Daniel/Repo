from serpapi.google_search_results import GoogleSearch
from config import SERPAPI_KEY

def search_web(query):
    params = {
        "q": query,
        "api_key": SERPAPI_KEY,
        "num": 3
    }

    search = GoogleSearch(params)
    results = search.get_dict()

    output = ""

    if "organic_results" in results:
        for r in results["organic_results"][:3]:
            title = r.get("title", "")
            snippet = r.get("snippet", "")
            url = r.get("link", "")
            output += f"- {title}: {snippet} ({url})\n"
    return output if output else "No results found."