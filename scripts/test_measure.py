import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from measure import read_counts, report, snapshot


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_snapshot(self):
        post = self.root / "posts/example/index.html"
        post.parent.mkdir(parents=True)
        post.write_text("""
            <link rel="canonical" href="https://example.org/posts/example/">
            <script type="application/ld+json">{"@type":"BlogPosting"}</script>
            <h2 id="answer">어떤 경우인가?<a hidden>#</a></h2>
        """, encoding="utf-8")
        search = self.root / "pages.csv"
        search.write_text('상위 페이지,클릭수,노출수,CTR\nhttps://example.org/posts/example/,0,"1,000",0%\n',
                          encoding="utf-8-sig")
        output = self.root / "snapshot.csv"
        with redirect_stdout(io.StringIO()):
            snapshot(self.root, output, search)
        self.assertIn("어떤 경우인가?,1000,0,", output.read_text(encoding="utf-8-sig"))
        self.assertEqual(read_counts(output), {
            "https://example.org/posts/example/": {"clicks": 0, "impressions": 1000}
        })
        with self.assertRaises(FileExistsError):
            snapshot(self.root, output)

    def test_matched_totals_and_missing_data(self):
        before = {"a": {"impressions": 100, "clicks": 10}, "b": {"impressions": 900, "clicks": 0}}
        after = {"a": {"impressions": 100, "clicks": 20, "answer_views": 0, "content_views": 0},
                 "b": {"impressions": 900, "clicks": 10, "bing_citations": 3},
                 "new": {"impressions": 1000, "clicks": 70}}
        with redirect_stdout(io.StringIO()) as stream:
            report(before, after)
        table = stream.getvalue()
        self.assertIn("| 검색 CTR | 2 | 1.00% | 3.00% | +2.00%p | 5.00% |", table)
        self.assertIn("| Bing AI 인용 | 0 | — | — | — | 3 |", table)
        self.assertIn("| 답변 문단 노출률 | 0 | — | — | — | — |", table)

    def test_invalid_counts(self):
        source = self.root / "pages.csv"
        for rows in ["a,1,2\na,1,2", "a,-1,2", "a,1,0", "a,1.5,2"]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                source.write_text("Top pages,Clicks,Impressions\n" + rows, encoding="utf-8")
                read_counts(source, search=True)


if __name__ == "__main__":
    unittest.main()
