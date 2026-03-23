# search.py

from serpapi import GoogleSearch  # optional if you use SERPAPI
from config import SERPAPI_KEY    # optional
import requests
from bs4 import BeautifulSoup
from readability import Document
import re

HEADERS = {"User-Agent": "Mozilla/5.0"}

# ------------------------------
# Clean Text
# ------------------------------
def clean_text(text):
    text = re.sub(r"\s+", " ", text)
    return text.strip()

# ------------------------------
# Extract Main Content from HTML
# ------------------------------
def extract_main_content(html):
    try:
        doc = Document(html)
        soup = BeautifulSoup(doc.summary(), "html.parser")
        paragraphs = soup.find_all("p")
        return " ".join([p.text for p in paragraphs[:5]])
    except:
        return ""

# ------------------------------
# Get Google Links (Not snippets)
# ------------------------------
def get_google_links(query):
    url = f"https://www.google.com/search?q={query}"
    res = requests.get(url, headers=HEADERS)
    soup = BeautifulSoup(res.text, "html.parser")
    links = []

    for a in soup.select("a"):
        href = a.get("href", "")
        if "/url?q=" in href:
            link = href.split("/url?q=")[1].split("&")[0]
            if "google" not in link:
                links.append(link)

    return links[:5]

# ------------------------------
# Fetch Page Content
# ------------------------------
def fetch_page(url):
    try:
        res = requests.get(url, headers=HEADERS, timeout=5)
        if res.status_code == 200:
            return extract_main_content(res.text)
    except:
        return ""
    return ""

# ------------------------------
# Rank Source Quality
# ------------------------------
def rank_source(url):
    score = 0
    if any(domain in url for domain in ["wikipedia", ".edu", ".gov"]):
        score += 3
    if "reddit" in url:
        score += 1
    if "blog" in url:
        score -= 1
    return score

# ------------------------------
# Deep Search Engine
# ------------------------------
def deep_search(query):
    queries = [
        query,
        query + " detailed explanation",
        query + " theory",
        query + " misconceptions",
        query + " real world applications"
    ]

    all_data = []

    for q in queries:
        links = get_google_links(q)
        for link in links:
            content = fetch_page(link)
            if content:
                score = rank_source(link)
                all_data.append((score, content))

    # Sort by quality
    all_data.sort(key=lambda x: x[0], reverse=True)

    # Extract top content
    results = [clean_text(c[1]) for c in all_data[:10]]

    # Remove duplicates
    unique = list(dict.fromkeys(results))

    return "\n\n".join(unique[:8])

# ------------------------------
# Decide if Query Needs Deep Search
# ------------------------------
def needs_deep_search(text):
    keywords = [
        "explain", "why", "how", "deep", "detail",
        "theory", "full explanation", "research"
    ]
    return any(k in text.lower() for k in keywords)

# ------------------------------
# Smart Web Controller
# ------------------------------
def search_web(query):
    deep_keywords = [
        "explain", "why", "how", "detail",
        "deep", "theory", "research", "full"
    ]

    if any(k in query.lower() for k in deep_keywords):
        return deep_search(query)
    else:
        # Lightweight search (top 3 results)
        links = get_google_links(query)
        results = []

        for link in links[:3]:
            content = fetch_page(link)
            if content:
                results.append(clean_text(content))

        return "\n\n".join(results[:3])