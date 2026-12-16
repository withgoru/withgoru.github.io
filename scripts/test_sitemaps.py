import hashlib
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

import ai_monitor
import ai_sources
import sitemaps

BASE = ai_sources.SITE
POST = BASE + "posts/test/"


def xml(*urls):
    entries = "".join(f"<url><loc>{url}</loc><lastmod>2026-12-16</lastmod></url>" for url in urls)
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'.encode()


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            BASE + "sitemap.xml": xml(BASE, POST),
            BASE + "sitemap-posts.xml": xml(POST),
            BASE + "posts/index.xml": f'<rss version="2.0"><channel><item><link>{POST}</link></item></channel></rss>'.encode(),
            BASE + "robots.txt": f"User-agent: *\nDisallow:\nSitemap: {BASE}sitemap.xml\nSitemap: {BASE}sitemap-posts.xml\n".encode(),
            POST: b"<html>Test</html>",
        }

    def test_live_checks_exact_urls(self):
        digest = hashlib.sha256(self.files[BASE + "sitemap.xml"]).hexdigest()
        with patch("sitemaps.fetch", side_effect=self.files.__getitem__) as fetch, redirect_stdout(io.StringIO()):
            sitemaps.check_live(BASE, POST, digest)
            self.assertEqual(len(self.files), fetch.call_count)
            with self.assertRaisesRegex(ValueError, "differs from this build"):
                sitemaps.check_live(BASE, POST, "old")

    def test_bad_discovery_files(self):
        robots = self.files[BASE + "robots.txt"]
        for name, data in [
                ("sitemap-posts.xml", xml(BASE, POST)),
                ("sitemap-posts.xml", xml(POST, POST)),
                ("sitemap-posts.xml", xml(POST).replace(b"12-16", b"12-15")),
                ("sitemap.xml", b"<html>not found</html>"),
                ("posts/index.xml", b"<rss>"),
                ("posts/index.xml", b'<rss version="2.0"><channel/></rss>'),
                ("robots.txt", robots.replace(b"Disallow:", b"Disallow: /")),
                ("robots.txt", robots.replace(b"sitemap-posts.xml", b"other.xml"))]:
            files = {**self.files, BASE + name: data}
            with self.subTest(name=name, data=data), patch("sitemaps.fetch", side_effect=files.__getitem__):
                with self.assertRaises(ValueError):
                    sitemaps.check_live(BASE)

    @patch("sitemaps.build_opener")
    def test_http_errors_identify_the_address(self, opener):
        url = BASE + "sitemap-posts.xml"
        opener.return_value.open.side_effect = HTTPError(url, 404, "Not Found", {}, None)
        with self.assertRaisesRegex(ValueError, "sitemap-posts.xml returned HTTP 404"):
            sitemaps.fetch(url)

    @patch("sitemaps.build_opener")
    def test_html_error_with_http_200(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.status = 200
        response.headers.get_content_type.return_value = "text/html"
        with self.assertRaisesRegex(ValueError, "text/html"):
            sitemaps.fetch(BASE + "sitemap.xml")


class SearchConsoleTests(unittest.TestCase):
    @patch.dict(os.environ, {"GSC_ACCESS_TOKEN": "private-test-token"}, clear=True)
    @patch("ai_sources.post")
    @patch("ai_sources.urlopen")
    def test_pending_download_and_unlisted(self, get, post):
        payload = {"sitemap": [
            {"path": BASE + "sitemap.xml", "isPending": True, "lastSubmitted": "2026-12-16T08:00:00Z"},
            {"path": BASE + "posts/index.xml", "isPending": False, "type": "rssFeed",
             "lastDownloaded": "2026-12-15T12:00:00Z", "errors": "0", "warnings": "1"},
            {"path": BASE + "sitemap-posts.xml?v=1", "errors": "99"}]}
        get.return_value = io.BytesIO(json.dumps(payload).encode())
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            args = ai_monitor.build_parser().parse_args(["--gsc-sitemaps", "--output", tmp])
            self.assertEqual(ai_monitor.main(args), 0)
            post.assert_not_called()
            req = get.call_args.args[0]
            self.assertEqual(req.get_method(), "GET")
            self.assertTrue(req.full_url.endswith("/sites/https%3A%2F%2Fwithgoru.github.io%2F/sitemaps"))
            report = (Path(tmp) / "report.md").read_text()
            self.assertIn("| sitemap.xml | — | 예 | 2026-12-16T08:00:00Z | — | — | — |", report)
            self.assertIn("| posts/index.xml | rssFeed | 아니요 | — | 2026-12-15T12:00:00Z | 0 | 1 |", report)
            self.assertIn("| sitemap-posts.xml | 제출 목록에 없음", report)
            self.assertNotIn("private-test-token", (Path(tmp) / "history.json").read_text())

    @patch.dict(os.environ, {"GSC_ACCESS_TOKEN": "test"}, clear=True)
    @patch("ai_sources.google", return_value={"/posts/a/": {"impressions": 8, "clicks": 2}})
    @patch("ai_sources.google_sitemaps", side_effect=HTTPError("url", 403, "forbidden", {}, None))
    def test_permission_failure_preserves_search_result(self, get, search):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), patch("sys.stderr", io.StringIO()):
            args = ai_monitor.build_parser().parse_args(["--collect", "--output", tmp])
            self.assertEqual(ai_monitor.main(args), 1)
            report = (Path(tmp) / "report.md").read_text()
            self.assertIn("GSC 사이트맵 수집 실패 (HTTP 403)", report)
            self.assertIn("| 8 | 2 | 25.0% |", report)
            self.assertNotIn("제출 목록에 없음", report)
