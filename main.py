#!/usr/bin/env python
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import requests
import sys
from urllib.parse import quote


SEARCH_BASE = "https://www.grokipedia.com"
PAGE_BASE = "https://grokipedia.com"


def fetch_rendered_html(url):
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        page.wait_for_timeout(2000)
        html = page.content()
        browser.close()
        return html


def search_grokipedia(query):
    search_url = f"{SEARCH_BASE}/search?q={quote(query)}"
    print(f"Searching Grokipedia for: {query}")
    html = fetch_rendered_html(search_url)
    soup = BeautifulSoup(html, "html.parser")

    # line-clamp-1 is the only common attribute i found in the spans with children that contain the article titles
    span = soup.find("span", class_=lambda c: c and "line-clamp-1" in c)
    if not span:
        print("No search results found.")
        return None

    inner = span.find("span")
    if not inner or not inner.get_text(strip=True):
        print("Could not extract article title.")
        return None

    title = inner.get_text(strip=True)
    return title


def get_article_text(title):
    safe_title = title.replace(" ", "_")
    article_url = f"{PAGE_BASE}/page/{safe_title}"
    print(f"Fetching article: {article_url}")

    response = requests.get(article_url, timeout=10)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    article = soup.find("article") or soup.find("div", class_="content") or soup
    for sup in article.find_all("sup"):
        sup.decompose()
    text = article.get_text(separator="\n", strip=True)
    return text


def save_to_file(text: str, title: str) -> None:
    safe_title = "".join(c if c.isalnum() or c in " _-." else "_" for c in title)
    filename = f"articles/{safe_title}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"\nArticle saved to: {filename}")


def main():
    if len(sys.argv) < 2:
        print("Usage: Grokipedia search <search terms>")
        sys.exit(1)

    query = " ".join(sys.argv[1:])
    title = search_grokipedia(query)
    if not title:
        sys.exit(0)

    print(f"\nTop result: {title}\n")
    text = get_article_text(title)
    save_to_file(text, title)
    #print(text)


if __name__ == "__main__":
    main()
