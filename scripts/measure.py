"""Create and compare private, per-post measurement snapshots."""

import argparse
import csv
import re
from pathlib import Path

from check_site import Page


COUNTS = {
    "impressions": "검색 노출",
    "clicks": "검색 클릭",
    "bing_citations": "Bing AI 인용",
    "ai_referrals": "AI 추천 유입",
    "content_views": "글 조회",
    "answer_views": "답변 문단 노출",
    "probe_runs": "질문 실행",
    "probe_citations": "대상 글 인용 응답",
    "probe_correct": "정확한 응답",
}
RATES = {
    "검색 CTR": ("clicks", "impressions"),
    "답변 문단 노출률": ("answer_views", "content_views"),
    "표본 인용률": ("probe_citations", "probe_runs"),
    "표본 정답률": ("probe_correct", "probe_runs"),
}
# Search Console page export headers in English and Korean.
HEADERS = {"top pages": "url", "상위 페이지": "url", "페이지": "url",
           "클릭수": "clicks", "노출수": "impressions"}


def read_counts(path, search=False):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        keys = [key.strip().lower() for key in reader.fieldnames or []]
        reader.fieldnames = [HEADERS.get(key, key) for key in keys]
        fields = set(reader.fieldnames)
        required = {"url", "clicks", "impressions"} if search else {"url", *COUNTS}
        if not required <= fields:
            raise ValueError(f"{path} 필수 열 누락 {sorted(required - fields)}")
        for row in reader:
            url = (row["url"] or "").strip()
            if not url or url in rows or None in row:
                raise ValueError(f"{path} {reader.line_num}행 URL 중복 또는 잘못된 행")
            counts = {}
            for key in (("clicks", "impressions") if search else COUNTS):
                value = (row[key] or "").strip()
                if not value:
                    continue
                if not re.fullmatch(r"[0-9]+|[0-9]{1,3}(,[0-9]{3})+", value):
                    raise ValueError(f"{path} {reader.line_num}행 {key}에 0 이상의 정수 필요")
                counts[key] = int(value.replace(",", ""))
            for part, total in RATES.values():
                if part in counts and total in counts and counts[part] > counts[total]:
                    raise ValueError(f"{path} {reader.line_num}행 {part} > {total}")
            rows[url] = counts
    return rows


def snapshot(root, output, search=None):
    metrics = read_counts(search, search=True) if search else {}
    posts = []
    for file in sorted(root.glob("posts/*/index.html")):
        page = Page(file.read_text(encoding="utf-8"))
        if "BlogPosting" not in page.schema or "noindex" in page.meta.get("robots", ""):
            continue
        url, = page.canonicals
        posts.append({"url": url, "question": page.answer_heading.strip(), **metrics.get(url, {})})
    if not posts:
        raise ValueError(f"{root} 측정할 공개 글이 없습니다.")
    matched = sum(row["url"] in metrics for row in posts)
    if search and not matched:
        raise ValueError(f"{search} 공개 글의 대표 주소와 일치하는 행이 없습니다.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["url", "question", *COUNTS])
        writer.writeheader()
        writer.writerows(posts)
    print(f"{output} 공개 글 {len(posts)}편, 질문 {sum(bool(p['question']) for p in posts)}개, 검색 데이터 일치 {matched}편")


def report(before, after):
    common = before.keys() & after.keys()
    print(f"공통 글 {len(common)}편, 이전에만 {len(before) - len(common)}편, 이후에만 {len(after) - len(common)}편\n")
    print("| 지표 | 비교 글 수 | 이전 | 이후 | 증감 | 이후 전체 |")
    print("|---|---:|---:|---:|---:|---:|")

    def metric(label, key, denominator=None):
        def available(rows):
            return {url for url, row in rows.items()
                    if key in row and (not denominator or denominator in row)}

        def aggregate(rows, urls):
            if not urls:
                return None
            total = sum(rows[url][key] for url in urls)
            if not denominator:
                return total
            size = sum(rows[url][denominator] for url in urls)
            return 100 * total / size if size else None

        def fmt(value, delta=False):
            if value is None:
                return "—"
            sign = "+" if delta else ""
            if denominator:
                return f"{value:{sign}.2f}" + ("%p" if delta else "%")
            return f"{value:{sign},}"

        current = available(after)
        paired = available(before) & current
        old, new = aggregate(before, paired), aggregate(after, paired)
        change = None if old is None or new is None else new - old
        print(f"| {label} | {len(paired)} | {fmt(old)} | {fmt(new)} | {fmt(change, True)} | {fmt(aggregate(after, current))} |")

    for field, label in COUNTS.items():
        metric(label, field)
    for label, columns in RATES.items():
        metric(label, *columns)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Create a CSV for a production build")
    init.add_argument("root", type=Path)
    init.add_argument("output", type=Path)
    init.add_argument("--search", type=Path, help="Search Console pages CSV")
    compare = commands.add_parser("compare", help="Print a Markdown comparison")
    compare.add_argument("before", type=Path)
    compare.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "init":
            snapshot(args.root, args.output, args.search)
        else:
            report(read_counts(args.before), read_counts(args.after))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
