import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

import ai_monitor as monitor
import ai_sources as api


class SourceTests(unittest.TestCase):
    @patch("ai_sources.post")
    def test_google_ai_scope(self, post):
        post.return_value = {"rows": [{"keys": [api.SITE + "posts/test/"], "clicks": 0, "impressions": 12},
                                     {"keys": [api.SITE], "clicks": 1, "impressions": 2}]}
        data = api.google("test", api.SITE, "2026-12-07", "2026-12-13")
        url, body, headers = post.call_args.args
        self.assertIn("https%3A%2F%2Fwithgoru.github.io%2F", url)
        self.assertEqual(headers["Authorization"], "Bearer test")
        self.assertEqual(body["scope"], "generativeAi")
        self.assertEqual(body["dimensions"], ["page"])
        self.assertEqual(data, {"/posts/test/": {"clicks": 0, "impressions": 12}})
        post.return_value = {}
        self.assertEqual(api.google("test", api.SITE, "2026-12-07", "2026-12-13"), {})

    def test_bing(self):
        url = api.SITE + "posts/test/"
        self.assertEqual(api.bing(f'\ufeffPages,Citations\r\n{url},"1,024"'), {"/posts/test/": 1024})
        self.assertEqual(api.bing(f"페이지,인용 수\n{url},0"), {"/posts/test/": 0})
        for csv in [f"URL,Clicks\n{url},1", f"URL,Citations\n{url},-1", f"URL,Citations\n{url},2\n{url},1"]:
            with self.assertRaises(ValueError):
                api.bing(csv)

    @patch("ai_sources.post")
    def test_openai_only_cited_urls(self, post):
        search = {"type": "web_search_call", "status": "completed", "action": {"sources": [{"url": api.SITE}]}}
        part = {"type": "output_text", "text": api.SITE, "annotations": [{"type": "url_citation", "url": "https://example.com/"}]}
        post.return_value = {"model": "example", "status": "completed",
                             "output": [search, {"type": "message", "content": [part]}]}
        self.assertEqual(api.openai("key", "model", "질문"), ("example", {"https://example.com/"}))
        self.assertNotIn("withgoru", post.call_args.args[1]["input"])
        self.assertEqual(post.call_args.args[1]["max_tool_calls"], 1)
        search["status"] = "failed"
        with self.assertRaises(ValueError):
            api.openai("key", "model", "질문")

    @patch("ai_sources.post")
    def test_claude_search_errors_and_citations(self, post):
        search = {"type": "web_search_tool_result", "content": [{"url": "https://example.com"}]}
        text = {"type": "text", "text": "답변", "citations": [{"type": "web_search_result_location", "url": api.SITE}]}
        post.return_value = {"model": "example", "stop_reason": "end_turn", "content": [search, text]}
        self.assertEqual(api.anthropic("key", "model", "질문"), ("example", {api.SITE}))
        search["content"] = {"type": "web_search_tool_result_error"}
        with self.assertRaises(ValueError):
            api.anthropic("key", "model", "질문")


class MonitorTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    @patch("ai_sources.post")
    @patch("ai_monitor.urlopen")
    def test_start_without_data(self, fetch, post):
        slug = "ai-literacy-part4"
        url = f"{api.SITE}posts/{slug}/"
        sitemap = io.BytesIO(f"<urlset><url><loc>{url}</loc></url></urlset>".encode())
        page = io.BytesIO(f'<link rel="canonical" href="{url}"><h2 id="answer">질문</h2>'.encode())
        page.status = 200
        fetch.side_effect = [sitemap, page]
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            parser = monitor.build_parser()
            self.assertEqual(monitor.main(parser.parse_args(["--output", tmp, "--public"])), 0)
            self.assertEqual(monitor.main(parser.parse_args(["--output", tmp, "--collect"])), 0)
            report = (Path(tmp) / "report.md").read_text()
            self.assertIn("Google 미측정", report)
            self.assertIn("Bing 미측정", report)
            self.assertIn("| 예 | 200 | 예 | 예 |", report)
            self.assertIn("| 아니요 | — | — | — |", report)
            self.assertNotIn("0.0%", report)
            self.assertEqual(fetch.call_count, 2)
            post.assert_not_called()

    def test_sample_denominators_and_resume(self):
        week = {}
        selected = {"/posts/a/": "A", "/posts/b/": "B", "/posts/c/": "C", "/posts/d/": "D"}
        with patch.dict(monitor.PROVIDERS, {"test": unittest.mock.Mock(side_effect=[
            ("version", {api.SITE + "posts/a?source=test", api.SITE + "posts/a/#anchor"}),
            ("version", {api.SITE + "series/ai-literacy/"}),
            ("version", {"https://withgoru.github.io.example.com/posts/c/"}),
            HTTPError("url", 429, "limit", {}, None), ("version", set())])}):
            def run():
                return monitor.probe("test", "secret", "model", selected, week, lambda: None)

            self.assertTrue(run())
            self.assertIn("| 3/4 | 1 | 66.7% | 33.3% | 1 |", monitor.report({"2026-12-13": week}))
            self.assertFalse(run())
            self.assertIn("| 4/4 | 0 | 50.0% | 25.0% | 1 |", monitor.report({"2026-12-13": week}))
            self.assertFalse(run())
            self.assertEqual(monitor.PROVIDERS["test"].call_count, 5)
            self.assertNotIn("secret", json.dumps(week))
            self.assertNotIn("source=test", json.dumps(week))

    @patch.dict(os.environ, {}, clear=True)
    @patch("ai_sources.google_sitemaps", return_value={})
    @patch("ai_sources.post")
    def test_weekly_collection_and_offline_plan(self, post, sitemaps):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            folder = Path(tmp)
            site = folder / "sitemap.xml"
            site.write_text(f"<urlset><url><loc>{api.SITE}posts/ai-literacy-part4/</loc></url></urlset>")
            end = monitor.latest_sunday()
            args = monitor.build_parser().parse_args(["--output", tmp, "--sitemap", str(site)])
            os.environ.update(GSC_ACCESS_TOKEN="test", BING_WEEK_END=end.isoformat(),
                              BING_AI_CSV=f"URL,Citations\n{api.SITE}posts/test/,3",
                              OPENAI_API_KEY="test", OPENAI_MODEL="mock")
            self.assertEqual(monitor.main(args), 0)
            post.assert_not_called()
            sitemaps.assert_not_called()
            args.collect = True
            post.return_value = {"rows": [{"keys": [api.SITE + "posts/test/"], "clicks": 1, "impressions": 5}]}
            self.assertEqual(monitor.main(args), 0)
            post.assert_called_once()
            args.end = end - monitor.timedelta(days=7)
            post.return_value = {}
            self.assertEqual(monitor.main(args), 0)
            sitemaps.assert_called_once_with("test", api.SITE)
            report = (folder / "report.md").read_text(encoding="utf-8")
            self.assertIn(f"| {end} | 5 | 1 | 20.0% | 3 |", report)
            self.assertIn(f"| {args.end} | — | — | — | — |", report)
            self.assertNotIn("GSC_ACCESS_TOKEN", report)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test", "OPENAI_MODEL": "mock"}, clear=True)
    def test_paid_pilot_is_fixed_and_opt_in(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            site = Path(tmp) / "sitemap.xml"
            targets = ["pro-git-internals-ch3-part3", "ai-literacy-part4", "ai-era-go-and-rust-part1"]
            def publish(slugs):
                urls = "".join(f"<url><loc>{api.SITE}posts/{s}/</loc></url>" for s in slugs)
                site.write_text(f"<urlset>{urls}</urlset>")
            publish(targets + ["pro-git-internals-ch1"])
            args = monitor.build_parser().parse_args(["--output", tmp, "--sitemap", str(site)])
            with patch.dict(monitor.PROVIDERS, {"openai": unittest.mock.Mock(return_value=("mock", set()))}):
                self.assertEqual(monitor.main(args), 0)
                monitor.PROVIDERS["openai"].assert_not_called()
                args.probes = True
                self.assertEqual(monitor.main(args), 0)
                publish(targets[1:] + ["pro-git-internals-ch1"])
                self.assertEqual(monitor.main(args), 0)
                self.assertEqual(monitor.PROVIDERS["openai"].call_count, 3)
            history = json.loads((Path(tmp) / "history.json").read_text())
            week = history[monitor.latest_sunday().isoformat()]
            self.assertEqual(list(week["probes"]["openai/mock"]), [f"/posts/{s}/" for s in targets])

    @patch("ai_sources.post")
    def test_official_csv_import(self, post):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            google, bing = Path(tmp) / "google.csv", Path(tmp) / "bing.csv"
            google.write_text(f"상위 페이지,클릭수,노출수\n{api.SITE}posts/test/,1,4\n{api.SITE},3,10\n")
            bing.write_text(f"Page,Citations\n{api.SITE}posts/test/,0\n")
            args = monitor.build_parser().parse_args(["--output", tmp, "--google-ai", str(google), "--bing", str(bing)])
            with self.assertRaises(ValueError):
                monitor.main(args)
            args.end = monitor.latest_sunday()
            self.assertEqual(monitor.main(args), 0)
            post.assert_not_called()
            report = (Path(tmp) / "report.md").read_text()
            self.assertIn(f"| {args.end} | 4 | 1 | 25.0% | 0 |", report)
