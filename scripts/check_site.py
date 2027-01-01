"""Check a minified production build with the Python standard library."""

import argparse
import hashlib
import json
import re
import struct
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from sitemaps import check_discovery

# Separate GitHub Pages project sites served under the same custom domain.
EXTERNAL_PATHS = ("/vimorium/", "/ulsan-bloom/")


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.links = []
        self.canonicals = []
        self.alternates = {}
        self.authors = []
        self.series_parent = None
        self.series_links = []
        self.in_contents = False
        self.neighbors = {}
        self.in_related = False
        self.related = []
        self.answer_heading = ""
        self.in_question = False
        self.meta = {}
        self.schema = {}
        self.ld = False
        self.title_link = None
        self.titles = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "h2" and attrs.get("id") == "answer":
            self.in_question = True
        if tag == "a" and "hidden" in attrs:
            self.in_question = False
        if tag == "meta":
            # The first og:image is the preferred image for multi-image posts.
            self.meta.setdefault(attrs.get("name") or attrs.get("property"), attrs.get("content"))
        if tag == "script":
            self.ld = attrs.get("type") == "application/ld+json"
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        if tag == "link" and "hreflang" in attrs:
            self.alternates[attrs["hreflang"]] = attrs["href"]
        if tag == "a" and attrs.get("rel") == "author":
            self.authors.append(attrs["href"])
        classes = set(attrs.get("class", "").split())
        if tag == "ol" and "series-contents" in classes:
            self.in_contents = True
        if tag == "aside" and "related-posts" in classes:
            self.in_related = True
        if tag == "a":
            if "series-parent" in classes:
                self.series_parent = attrs["href"]
            if self.in_contents:
                self.series_links.append(attrs["href"])
            if self.in_related:
                self.related.append(attrs["href"])
            for name in ("prev", "next"):
                if name in classes:
                    self.neighbors[name] = attrs["href"]
        if self.in_contents and attrs.get("aria-current") == "page":
            self.series_links.append(None)
        if tag == "a" and {"post-title-link", "entry-link"} & set(attrs.get("class", "").split()):
            self.title_link = ""
        if tag in ("a", "link", "script", "img"):
            url = attrs.get("href") or attrs.get("src")
            if url:
                self.links.append(url)

    def handle_data(self, data):
        if self.in_question:
            self.answer_heading += data
        if self.ld:
            obj = json.loads(data)
            self.schema[obj["@type"]] = obj
        if self.title_link is not None:
            self.title_link += data

    def handle_endtag(self, tag):
        if tag == "h2":
            self.in_question = False
        if tag == "ol":
            self.in_contents = False
        if tag == "aside":
            self.in_related = False
        if tag == "script":
            self.ld = False
        if tag == "a" and self.title_link is not None:
            self.titles.append(self.title_link.strip())
            self.title_link = None


def check_series(pages, sitemap, base, verify):
    hubs = [path for path in pages if re.fullmatch(r"/series/[^/]+/", path)]
    verify(hubs and "/series/" in pages, "Missing series guides")
    for hub in hubs:
        guide = pages[hub]
        url = urljoin(base, hub)
        verify(hub in pages["/"].links and hub in pages["/series/"].links, f"{hub} missing link")
        verify(url in sitemap, f"{hub} missing from sitemap")
        items = guide.schema.get("CollectionPage", {}).get("mainEntity", {}).get("itemListElement", [])
        entries = guide.series_links
        verify(entries and len(set(entries)) == len(entries), f"{hub} empty or duplicate entries")
        verify([item["url"] for item in items] == [urljoin(base, p) for p in entries],
               f"{hub} JSON-LD differs from visible order")
        for i, path in enumerate(entries):
            if path not in pages:
                continue  # The link checker reports missing files.
            post = pages[path]
            parent = post.schema.get("BlogPosting", {}).get("isPartOf", {})
            verify(post.series_parent == hub and parent.get("@id") == url, f"{path} series parent")
            verify(post.series_links == entries[:i] + [None] + entries[i+1:], f"{path} series order")
            neighbors = {}
            if i:
                neighbors["prev"] = entries[i-1]
            if i + 1 < len(entries):
                neighbors["next"] = entries[i+1]
            verify(post.neighbors == neighbors, f"{path} incorrect previous/next links")
            verify(not set(post.related).intersection(entries), f"{path} repeated series recommendation")


def check_card(root, page, article, path, base, verify):
    image = page.meta.get("og:image")
    images = article.get("image") or []
    verify(image and image == page.meta.get("twitter:image") and images[0:1] == [image],
           f"{path} inconsistent social images")
    if not image or not image.startswith(urljoin(base, "social/")):
        return  # Manually supplied covers may use a different format or size.
    file = root / unquote(urlsplit(image).path).lstrip("/")
    if not file.is_file():
        return  # Reported by check_link.
    data = file.read_bytes()
    verify(data[:8] == b"\x89PNG\r\n\x1a\n" and data[16:24] == struct.pack(">II", 1200, 630),
           f"{path} expected a 1200x630 PNG")
    verify(hashlib.sha256(data).hexdigest() == file.stem.rsplit(".", 1)[-1],
           f"{path} mismatched card fingerprint")
    verify(page.meta.get("og:image:width") == "1200" and page.meta.get("og:image:height") == "630"
           and page.meta.get("og:image:type") == "image/png" and page.meta.get("og:image:alt")
           and page.meta["og:image:alt"] == page.meta.get("twitter:image:alt"),
           f"{path} incorrect image metadata")


def check(root, base):
    pages = {}
    errors = []
    for file in root.rglob("index.html"):
        if file.as_posix().endswith("/page/1/index.html"):
            continue  # Hugo redirect alias
        path = "/" + file.relative_to(root).as_posix().removesuffix("index.html")
        pages[path] = Page(file.read_text(encoding="utf-8"))

    def verify(condition, message):
        if not condition:
            errors.append(message)

    def check_link(source, link):
        target = urlsplit(urljoin(urljoin(base, source), link))
        if target.netloc != urlsplit(base).netloc:
            return
        path = unquote(target.path)
        normalized = path if path.endswith("/") else path + "/"
        if any(normalized.startswith(prefix) for prefix in EXTERNAL_PATHS):
            return
        file = root / path.lstrip("/")
        if path.endswith("/"):
            file = file / "index.html"
        verify(file.is_file(), f"{source} -> missing {link}")
        if target.fragment and path in pages:
            verify(unquote(target.fragment) in pages[path].ids, f"{source} -> missing anchor {link}")

    sitemap, feed_posts = check_discovery(lambda name: (root / name).read_bytes(), base)
    for url in sitemap:
        path = unquote(urlsplit(url).path)
        verify(path in pages and "noindex" not in pages[path].meta["robots"]
               and url == urljoin(base, path), f"Bad sitemap URL {url}")

    person = pages["/about/"].schema.get("ProfilePage", {}).get("mainEntity", {})
    verify(person.get("url") == urljoin(base, "/about/") and person.get("@id"), "Missing author profile")
    posts = set()
    for path, page in pages.items():
        expected = urljoin(base, path)
        verify(page.canonicals == [expected], f"{path} canonical {page.canonicals}")
        verify(page.alternates.get("ko") == expected, f"{path} hreflang")
        verify(page.meta.get("og:url") == expected, f"{path} og:url")
        verify(page.meta.get("description"), f"{path} missing description")
        verify(all(page.titles), f"{path} empty title link")
        for link in page.links:
            check_link(path, link)
        if page.meta.get("og:image"):
            check_link(path, page.meta["og:image"])
        if "BreadcrumbList" in page.schema:
            items = page.schema["BreadcrumbList"]["itemListElement"]
            verify(len(items) >= 2 and items[-1]["item"] == expected, f"{path} breadcrumbs")
        if re.fullmatch(r"/posts/[^/]+/", path) and "noindex" not in page.meta["robots"]:
            posts.add(expected)
            verify(len(page.related) <= 3 and len(page.related) == len(set(page.related))
                   and path not in page.related, f"{path} invalid recommendations")
            verify(expected in sitemap, f"{path} missing from sitemap")
            article = page.schema.get("BlogPosting", {})
            check_card(root, page, article, path, base, verify)
            verify(article.get("url") == expected and article.get("author"), f"{path} BlogPosting")
            verify(article.get("dateModified") == sitemap.get(expected), f"{path} lastmod")
            if page.meta.get("author") == person.get("name"):
                verify(article.get("author") == person and "/about/" in page.authors, f"{path} author")

    check_series(pages, sitemap, base, verify)
    verify(posts and "WebSite" in pages["/"].schema, "Missing posts or WebSite")
    verify("noindex" in Page((root / "404.html").read_text()).meta["robots"], "Indexable 404")
    verify("noindex" in pages["/search/"].meta["robots"], "Indexable search")
    feeds = list(root.rglob("index.xml"))
    for feed in feeds:
        for item in ET.parse(feed).findall("./channel/item"):
            source = item.findtext("link")
            body = item.findtext("{*}encoded", "")
            if source in posts:
                verify(body, f"{source} missing RSS content")
            for link in Page(body).links:
                verify(urlsplit(link).scheme, f"{source} relative RSS link {link}")
                check_link(source, link)
    verify(posts == set(feed_posts), "Published posts and RSS differ")
    if errors:
        raise SystemExit("\n".join(sorted(set(errors))))
    print(f"Checked {len(pages)} pages, {len(posts)} posts, {len(sitemap)} sitemap URLs and {len(feeds)} feeds")
    return next(url for url in feed_posts if url in posts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path("public"))
    parser.add_argument("--base", default="https://blog.withgoru.com/")
    parser.add_argument("--output", type=Path, help="GitHub Actions step output file")
    args = parser.parse_args()
    try:
        latest = check(args.root, args.base.rstrip("/") + "/")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.output:
        with args.output.open("a") as output:
            print(f"latest={latest}", file=output)
            digest = hashlib.sha256((args.root / "sitemap.xml").read_bytes()).hexdigest()
            print(f"sitemap_sha256={digest}", file=output)
