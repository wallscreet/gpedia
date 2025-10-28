import argparse
import sys
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
from playwright.sync_api import sync_playwright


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


def search_grokipedia(query, limit=1):
    search_url = f"{SEARCH_BASE}/search?q={quote(query)}"
    print(f"Searching Grokipedia for: {query}")
    html = fetch_rendered_html(search_url)
    soup = BeautifulSoup(html, "html.parser")

    spans = soup.find_all("span", class_=lambda c: c and "line-clamp-1" in c)
    titles = []

    for span in spans:
        inner = span.find("span")
        if inner and inner.get_text(strip=True):
            titles.append(inner.get_text(strip=True))
        if len(titles) >= limit:
            break

    if not titles:
        print("No search results found.")
    return titles


def get_article_text(title):
    safe_title = title.replace(" ", "_")
    article_url = f"{PAGE_BASE}/page/{safe_title}"
    print(f"\nFetching article: {article_url}")
    response = requests.get(article_url, timeout=10)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    article = soup.find("article") or soup.find("div", class_="content") or soup
    for sup in article.find_all("sup"):
        sup.decompose()
    text = article.get_text(separator="\n", strip=True)
    return text


def main():
    parser = argparse.ArgumentParser(
        description="Search Grokipedia and fetch top N article(s)."
    )
    parser.add_argument("query", nargs="+", help="Search terms")
    parser.add_argument(
        "-n", "--num", type=int, default=1, help="Number of top results to fetch"
    )
    args = parser.parse_args()

    query = " ".join(args.query)
    titles = search_grokipedia(query, args.num)
    if not titles:
        sys.exit(0)

    for i, title in enumerate(titles, start=1):
        print(f"\n=== [{i}] {title} ===")
        text = get_article_text(title)
        print(text)
        print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
