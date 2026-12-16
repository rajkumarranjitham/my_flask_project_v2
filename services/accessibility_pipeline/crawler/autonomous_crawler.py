from collections import deque
from urllib.parse import urldefrag, urljoin, urlsplit

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait


MAX_PAGES = 10
MAX_DEPTH = 3


def _origin(url):
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    default_port = 443 if parsed.scheme == "https" else 80
    return parsed.scheme.lower(), parsed.hostname.lower(), parsed.port or default_port


def extract_internal_links(driver, start_url):
    start_origin = _origin(start_url)
    current_url = getattr(driver, "current_url", start_url)
    links = set()

    for element in driver.find_elements(By.TAG_NAME, "a"):
        href = element.get_attribute("href")
        if not href:
            continue

        link, _fragment = urldefrag(urljoin(current_url, href))
        if _origin(link) == start_origin:
            links.add(link)

    return sorted(links)


def crawl_website(driver, start_url, max_pages=MAX_PAGES, max_depth=MAX_DEPTH):
    start_url, _fragment = urldefrag(start_url)
    start_origin = _origin(start_url)
    if start_origin is None:
        raise ValueError("The crawler requires an HTTP or HTTPS start URL.")

    max_pages = min(max(int(max_pages), 1), MAX_PAGES)
    max_depth = min(max(int(max_depth), 0), MAX_DEPTH)
    queue = deque([(start_url, 0)])
    visited = set()
    pages = []

    while queue and len(pages) < max_pages:
        current_url, depth = queue.popleft()
        if current_url in visited:
            continue

        driver.get(current_url)
        WebDriverWait(driver, 10).until(
            lambda browser: browser.execute_script(
                "return document.readyState"
            ) in {"interactive", "complete"}
        )
        visited.add(current_url)
        pages.append(current_url)

        if depth >= max_depth:
            continue

        for link in extract_internal_links(driver, start_url):
            if link not in visited and all(link != queued for queued, _ in queue):
                queue.append((link, depth + 1))

    return pages
