"""
link_checker.py — Find broken links on your website before your visitors do.

WHAT IT DOES
    Opens a page, collects every <a href> link, visits each one, and reports the ones
    that are broken (404, 500, timeouts...). Exits with code 1 if anything is broken,
    so GitHub Actions marks the run red and emails you.

RUN IT
    python scripts/link_checker.py https://techyzncode.com
"""
from __future__ import annotations

import argparse
import sys  # sys.exit() sets the exit code
from concurrent.futures import ThreadPoolExecutor  # check many links at once
from html.parser import HTMLParser  # built-in HTML reader, no install needed
from urllib.parse import urldefrag, urljoin  # turn "/about" into a full URL

import requests

HEADERS = {"User-Agent": "techyzncode-link-checker/1.0"}


class LinkCollector(HTMLParser):
    """HTMLParser calls handle_starttag() for every opening tag it sees."""

    def __init__(self) -> None:
        super().__init__()                   # run the parent class's setup first
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        # attrs is a list like [("href", "/about"), ("class", "nav")].
        href = dict(attrs).get("href")
        if href:
            self.links.append(href)


def extract_links(page_html: str, base_url: str) -> list[str]:
    """Return unique absolute http(s) links found in the HTML."""
    parser = LinkCollector()
    parser.feed(page_html)
    found = []
    for href in parser.links:
        # Skip things that are not web pages.
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        # urljoin("https://a.com/blog/", "../x") -> "https://a.com/x"
        # urldefrag removes the "#section" part so we don't check one page twice.
        absolute, _fragment = urldefrag(urljoin(base_url, href))
        if absolute.startswith(("http://", "https://")) and absolute not in found:
            found.append(absolute)
    return found


def check(url: str) -> tuple[str, int | str]:
    """Return (url, status_code) or (url, error_name)."""
    try:
        # HEAD is faster (no body), but some servers reject it; fall back to GET.
        r = requests.head(url, headers=HEADERS, timeout=10, allow_redirects=True)
        if r.status_code in (403, 405):
            r = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
        return url, r.status_code
    except requests.RequestException as exc:
        return url, type(exc).__name__


def main() -> None:
    parser = argparse.ArgumentParser(description="Report broken links on a page.")
    parser.add_argument("url")
    parser.add_argument("--workers", type=int, default=8, help="links checked in parallel")
    args = parser.parse_args()

    page = requests.get(args.url, headers=HEADERS, timeout=15)
    links = extract_links(page.text, args.url)
    print(f"Found {len(links)} links on {args.url}\n")

    # Threads let us wait for 8 slow websites at the same time instead of one by one.
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(check, links))

    # A link is broken if we got an error name (str) or a status >= 400.
    broken = [(u, s) for u, s in results if isinstance(s, str) or s >= 400]
    for url, status in results:
        mark = "✗" if (url, status) in broken else "✓"
        print(f"{mark} {status}  {url}")

    print(f"\n{len(broken)} broken / {len(links)} checked")
    sys.exit(1 if broken else 0)            # non-zero exit = failed run in CI


if __name__ == "__main__":
    main()
