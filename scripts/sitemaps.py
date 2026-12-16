"""Check the exact discovery URLs served by GitHub Pages or a local build."""

import argparse
import hashlib
import re
import time
import xml.etree.ElementTree as ET
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

SITEMAPS = ("sitemap.xml", "sitemap-posts.xml")
SUBMISSIONS = (*SITEMAPS, "posts/index.xml")
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def parse_xml(data, name):
    try:
        return ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError(f"{name} invalid XML: {exc}") from exc


def urlset(data, name, base):
    root = parse_xml(data, name)
    if root.tag != NS + "urlset" or not len(root):
        raise ValueError(f"{name} missing or empty sitemap urlset")
    entries = {}
    for node in root:
        loc = node.findtext(NS + "loc", "")
        if (node.tag != NS + "url" or len(node.findall(NS + "loc")) != 1
                or not loc.startswith(base) or loc in entries):
            raise ValueError(f"{name} invalid or duplicate URL: {loc}")
        entries[loc] = node.findtext(NS + "lastmod")
    return entries


def check_discovery(read, base, expected_hash=None):
    full = read(SITEMAPS[0])
    sitemap = urlset(full, SITEMAPS[0], base)
    posts = urlset(read(SITEMAPS[1]), SITEMAPS[1], base)
    expected = {url: stamp for url, stamp in sitemap.items()
                if re.fullmatch(re.escape(base) + r"posts/[^/]+/", url)}
    if posts != expected:
        raise ValueError("sitemap-posts.xml URLs or lastmod differ from sitemap.xml")

    rss = parse_xml(read("posts/index.xml"), "posts/index.xml")
    links = [item.findtext("link") for item in rss.findall("channel/item")]
    if rss.tag != "rss" or rss.get("version") != "2.0" or len(links) != len(set(links)) or set(links) != set(posts):
        raise ValueError("Expected RSS 2.0 with exactly one item per post in sitemap-posts.xml")

    robots = RobotFileParser()
    robots.parse(read("robots.txt").decode("utf-8").splitlines())
    for name in SITEMAPS:
        if urljoin(base, name) not in (robots.site_maps() or []):
            raise ValueError(f"robots.txt missing {name}")
    for name in (*SUBMISSIONS, *posts):
        if not robots.can_fetch("Googlebot", urljoin(base, name)):
            raise ValueError(f"robots.txt blocks {name}")
    if expected_hash and hashlib.sha256(full).hexdigest() != expected_hash:
        raise ValueError("Published sitemap.xml differs from this build")
    return sitemap, links


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    request = Request(url, headers={"Cache-Control": "no-cache"})
    allowed = {"application/xml", "text/xml", "application/rss+xml"}
    if url.endswith("/robots.txt"):
        allowed = {"text/plain"}
    elif url.endswith("/"):
        allowed = {"text/html"}
    try:
        stream = build_opener(NoRedirect).open(request, timeout=15)
    except HTTPError as exc:
        exc.close()
        raise ValueError(f"{url} returned HTTP {exc.code}") from exc
    except OSError as exc:
        raise ValueError(f"{url} could not be fetched: {exc}") from exc
    with stream as response:
        mime = response.headers.get_content_type()
        if response.status != 200 or mime not in allowed:
            raise ValueError(f"{url} returned HTTP {response.status}, {mime}")
        return response.read()


def check_live(base, latest=None, expected_hash=None):
    sitemap, links = check_discovery(lambda name: fetch(urljoin(base, name)), base, expected_hash)
    if latest and latest not in links:
        raise ValueError("Latest post missing from published sitemaps or feed")
    fetch(latest or links[0])
    print(f"Verified {len(sitemap)} sitemap URLs, {len(links)} posts, RSS, robots.txt and latest post")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="https://withgoru.github.io/")
    parser.add_argument("--latest")
    parser.add_argument("--sha256")
    parser.add_argument("--attempts", type=int, default=1, choices=range(1, 7))
    args = parser.parse_args()
    for attempt in range(args.attempts):
        try:
            check_live(args.base.rstrip("/") + "/", args.latest, args.sha256)
            break
        except (OSError, ValueError) as exc:
            if attempt + 1 == args.attempts:
                raise SystemExit(f"Published sitemap check failed: {exc}")
            print(f"Waiting for GitHub Pages ({exc})", flush=True)
            time.sleep(15)
