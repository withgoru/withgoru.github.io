"""Weekly generative search metrics and controlled web citation samples."""

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import ai_sources as api
from check_site import Page
from measure import read_counts
from sitemaps import SUBMISSIONS

QUESTIONS = Path(__file__).with_name("ai_questions.csv")
DEFAULT_LIMIT = 3
PROVIDERS = {"openai": api.openai, "anthropic": api.anthropic}
SOURCE_ERRORS = (OSError, ValueError, KeyError, IndexError, TypeError, csv.Error)


def latest_sunday():
    # Leave three days for Search Console to finalize the previous week.
    day = datetime.now(timezone.utc).date() - timedelta(days=3)
    return day - timedelta(days=(day.weekday() + 1) % 7)


def questions(sitemap):
    published = {api.site_path(item.text) for item in ET.parse(sitemap).findall("./{*}url/{*}loc")}
    with QUESTIONS.open(encoding="utf-8", newline="") as stream:
        pairs = [(f"/posts/{row['slug']}/", row["question"].strip()) for row in csv.DictReader(stream)]
    if len(dict(pairs)) != 30 or len({q for _, q in pairs}) != 30 or len(pairs) != 30:
        raise ValueError("서로 다른 글과 질문 30쌍이 필요합니다.")
    if any(not q or "withgoru" in q.lower() for _, q in pairs):
        raise ValueError("빈 질문이나 브랜드 이름이 있습니다.")
    return pairs, published


def public_snapshot(limit):
    with urlopen(api.SITE + "sitemap.xml", timeout=20) as response:
        pairs, published = questions(response)
    if not published - {None}:
        raise ValueError("운영 사이트맵에서 글을 찾지 못했습니다.")
    pages = {}
    for path, question in pairs[:limit]:
        row = pages[path] = {"question": question, "published": path in published}
        if not row["published"]:
            continue
        url = api.SITE.rstrip("/") + path
        try:
            with urlopen(url, timeout=20) as response:
                row["status"] = response.status
                page = Page(response.read().decode("utf-8"))
            row.update(canonical=page.canonicals == [url], answer=bool(page.answer_heading.strip()))
        except SOURCE_ERRORS as exc:
            row["error"] = error_code(exc)
    return {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "posts": len(published - {None}), "targets": len(set(dict(pairs)) & published),
            "pages": pages}


def google_csv(path):
    pages = {}
    for url, counts in read_counts(path, search=True).items():
        key = api.site_path(url)
        if not key:
            continue
        if key in pages or not {"clicks", "impressions"} <= counts.keys():
            raise ValueError("Google AI CSV에 중복 글 또는 비어 있는 클릭·노출 값이 있습니다.")
        pages[key] = counts
    return pages


def save(path, history):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def error_code(exc):
    # No request bodies, tokens, provider responses or private CSV data in logs.
    if isinstance(exc, HTTPError):
        exc.close()
        return f"HTTP {exc.code}"
    return type(exc).__name__


def probe(provider, key, model, selected, week, checkpoint):
    name = f"{provider}/{model}"
    group = week.setdefault("probes", {}).setdefault(name, {})
    planned = week.setdefault("planned", {})
    planned[name] = len(set(group) | set(selected))
    failures = 0
    for path, question in selected.items():
        prior = group.get(path, {})
        if prior.get("question", question) != question:
            raise ValueError("같은 주에 질문이 변경됐습니다. 다음 주에 새 질문을 사용하세요.")
        if "cited" in prior:
            continue
        row = {"question": question, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            actual, urls = PROVIDERS[provider](key, model, question)
            cited = sorted({p for url in urls if (p := api.site_path(url))})
            row.update(model=actual, cited=cited, site=any(map(api.on_site, urls)), sources=len(urls))
            failures = 0
        except SOURCE_ERRORS as exc:
            row["error"] = error_code(exc)
            failures += 1
        group[path] = row
        checkpoint()
        if failures >= 3 or row.get("error") in ("HTTP 401", "HTTP 403", "HTTP 429"):
            break
    return any("cited" not in group.get(path, {}) for path in selected)


def ratio(value, total):
    return f"{100 * value / total:.1f}%" if total else "—"


def sitemap_report(snapshot):
    lines = ["", "### Search Console 사이트맵", "",
             f"조회 시각 {snapshot['at']} · —는 응답에 값이 없음을 뜻합니다.", "",
             "| 경로 | 유형 | 처리 대기 | 마지막 제출 | 마지막 다운로드 | 오류 | 경고 |",
             "|---|---|---|---|---|---:|---:|"]
    for name in SUBMISSIONS:
        row = snapshot["items"].get(name)
        if row is None:
            lines.append(f"| {name} | 제출 목록에 없음 | — | — | — | — | — |")
            continue
        pending = {True: "예", False: "아니요", None: "—"}[row.get("isPending")]
        lines.append(f"| {name} | {row.get('type', '—')} | {pending} | {row.get('lastSubmitted', '—')} "
                     f"| {row.get('lastDownloaded', '—')} | {row.get('errors', '—')} | {row.get('warnings', '—')} |")
    return lines


def report(history):
    lines = ["# AI 검색과 인용 주간 보고서", "",
             "공식 수치는 일요일까지 7일간의 글별 데이터입니다. —는 미수집 또는 계산 불가입니다.",
             "", "| 종료일 | Google AI 노출 | 클릭 | CTR | Bing 인용 |",
             "|---|---:|---:|---:|---:|"]
    for end, week in sorted(history.items()):
        google = week.get("google", {})
        bing = week.get("bing", {})
        views = sum(page["impressions"] for page in google.values())
        clicks = sum(page["clicks"] for page in google.values())
        lines.append(f"| {end} | {views if google else '—'} | {clicks if google else '—'} "
                     f"| {ratio(clicks, views)} | {sum(bing.values()) if bing else '—'} |")
    if not any(week.get("probes") for week in history.values()):
        lines += ["", "## 웹 검색 API 표본", "", "미측정 — 유효한 API 표본이 없습니다."]
    else:
        lines += ["", "## 웹 검색 API 표본", "",
              "종료일은 공식 지표의 기준일입니다. 표본은 별도 실행 시점의 유효 응답만 집계합니다. 같은 모델과 질문 세트끼리 비교하세요.",
              "", "| 종료일 | 서비스와 모델 | 질문 세트 | 유효/계획 | 실패 | 사이트 인용률 | 목표 글 인용률 | 인용된 글 수 |",
              "|---|---|---|---:|---:|---:|---:|---:|"]
    for end, week in sorted(history.items()):
        for name, rows in sorted(week.get("probes", {}).items()):
            valid = {p: row for p, row in rows.items() if "cited" in row}
            total = len(valid)
            fingerprint = json.dumps(sorted((p, r["question"]) for p, r in valid.items()))
            sample = hashlib.sha256(fingerprint.encode()).hexdigest()[:8] if total else "—"
            blog = sum(r["site"] for r in valid.values())
            target = sum(p in r["cited"] for p, r in valid.items())
            unique = {p for r in valid.values() for p in r["cited"]}
            models = ", ".join(sorted({r["model"] for r in valid.values()}))
            label = name.split("/")[0] + "/" + (models or name.split("/", 1)[1])
            lines.append(f"| {end} | {label} | {sample} | {total}/{week['planned'][name]} | {len(rows)-total} "
                         f"| {ratio(blog, total)} | {ratio(target, total)} "
                         f"| {len(unique) if total else '—'} |")
    for end, week in sorted(history.items(), reverse=True):
        google, bing = week.get("google", {}), week.get("bing", {})
        lines += ["", f"## {end} 종료 주간", ""]
        for key, label in (("google", "Google"), ("bing", "Bing")):
            if label in week.get("errors", {}):
                continue
            if key not in week:
                lines.append(f"- {label} 미측정")
            elif not week[key]:
                lines.append(f"- {label} 집계에 포함할 글이 없습니다.")
        for source, error in week.get("errors", {}).items():
            lines.append(f"- {source} 수집 실패 ({error})")
        if "sitemaps" in week:
            lines.extend(sitemap_report(week["sitemaps"]))
        if "public" in week:
            snapshot = week["public"]
            lines += ["", "### 운영 사이트 점검", "",
                      f"{snapshot['at']} 기준 사이트맵 글 {snapshot['posts']}편, 평가 대상 {snapshot['targets']}편",
                      "", "| 질문과 목표 글 | 사이트맵 | HTTP | 대표 주소 일치 | #answer 소제목 |",
                      "|---|---|---|---|---|"]
            for path, row in snapshot["pages"].items():
                checks = [{True: "예", False: "아니요", None: "—"}[row.get(key)]
                          for key in ("published", "canonical", "answer")]
                status = row.get("error", row.get("status", "—"))
                lines.append(f"| [{row['question']}]({api.SITE.rstrip('/')}{path}) | {checks[0]} "
                             f"| {status} | {checks[1]} | {checks[2]} |")
        if google or bing:
            lines += ["", "### 글별 공식 지표", "", "| 글 | Google AI 노출 | 클릭 | Bing 인용 |", "|---|---:|---:|---:|"]
            for path in sorted(google.keys() | bing.keys()):
                page = google.get(path, {})
                lines.append(f"| [{path}]({api.SITE.rstrip('/')}{path}) | {page.get('impressions', '—')} "
                             f"| {page.get('clicks', '—')} | {bing.get(path, '—')} |")
        for name, rows in sorted(week.get("probes", {}).items()):
            lines += ["", f"### {name}", "", "| 실행일 UTC | 질문 | 목표 글 | 인용된 블로그 글 |", "|---|---|---|---|"]
            for path, row in rows.items():
                cited = ", ".join(row.get("cited", [])) or row.get("error", "기타 사이트 경로" if row.get("site") else "없음")
                lines.append(f"| {row['at'][:10]} | {row['question']} | {path} | {cited} |")
    return "\n".join(lines) + "\n"


def main(args):
    output = args.output
    path = output / "history.json"
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    end = args.end or latest_sunday()
    if end.weekday() != 6:
        raise ValueError("--end에는 일요일을 지정하세요.")
    if (args.bing or args.google_ai) and not args.end:
        raise ValueError("CSV의 집계 종료일을 --end로 지정하세요.")
    selected = {}
    if args.sitemap:
        pairs, published = questions(args.sitemap)
        # Select the fixed cohort first so an unpublished post is never replaced.
        selected = {path: q for path, q in pairs[:args.limit] if path in published}
        if args.require_all and not set(dict(pairs)) <= published:
            raise ValueError("사이트맵에서 대상 글을 확인하세요.")
        print(f"공개 대상 질문 {len(selected)}개")
        if not args.collect and not args.probes:
            for path, question in selected.items():
                print(path, question)
    if not (args.collect or args.gsc_sitemaps or args.public or args.probes or args.bing or args.google_ai):
        if args.sitemap:
            return 0
        if not history:
            raise ValueError("--sitemap, --collect, --bing 또는 기존 이력이 필요합니다.")
        (output / "report.md").write_text(report(history), encoding="utf-8")
        return 0

    providers = {}
    if args.probes:
        for provider in PROVIDERS:
            key = os.getenv(provider.upper() + "_API_KEY")
            model = os.getenv(provider.upper() + "_MODEL")
            if not model and not key:
                continue
            if not key or not model or not re.fullmatch(r"[A-Za-z0-9._:-]+", model):
                raise ValueError(f"{provider} API 키와 모델 이름을 함께 설정하세요.")
            if not selected or end != latest_sunday():
                raise ValueError("표본 검사는 최신 주차와 공개 사이트맵이 필요합니다.")
            providers[provider] = key, model
        if not providers:
            raise ValueError("표본 검사에 필요한 API 키와 모델 설정이 없습니다.")
    start = (end - timedelta(days=6)).isoformat()
    week = history.setdefault(end.isoformat(), {})
    errors = week.setdefault("errors", {})
    output.mkdir(parents=True, exist_ok=True)
    failed = False
    if args.public:
        if end != latest_sunday():
            raise ValueError("운영 점검은 현재 주차에만 기록합니다.")
        week["public"] = public_snapshot(args.limit)
        failed = any("error" in row for row in week["public"]["pages"].values())
    if args.google_ai:
        week["google"] = google_csv(args.google_ai)
        errors.pop("Google", None)
    if args.bing:
        week["bing"] = api.bing(args.bing.read_text(encoding="utf-8-sig"))
        errors.pop("Bing", None)
    token = os.getenv("GSC_ACCESS_TOKEN")
    prop = os.getenv("GSC_PROPERTY") or api.SITE
    if args.gsc_sitemaps and (not token or end != latest_sunday()):
        raise ValueError("사이트맵 상태 조회에는 GSC_ACCESS_TOKEN과 현재 주차가 필요합니다.")
    if args.gsc_sitemaps or (args.collect and token and end == latest_sunday()):
        try:
            items = api.google_sitemaps(token, prop)
            week["sitemaps"] = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "items": items}
            errors.pop("GSC 사이트맵", None)
        except SOURCE_ERRORS as exc:
            errors["GSC 사이트맵"] = error_code(exc)
            failed = True
    if args.collect:
        if token and not args.google_ai:
            try:
                week["google"] = api.google(token, prop, start, end.isoformat())
                errors.pop("Google", None)
            except SOURCE_ERRORS as exc:
                errors["Google"] = error_code(exc)
                failed = True
        if not args.bing and os.getenv("BING_AI_CSV") and os.getenv("BING_WEEK_END") == end.isoformat():
            try:
                week["bing"] = api.bing(os.environ["BING_AI_CSV"])
                errors.pop("Bing", None)
            except SOURCE_ERRORS as exc:
                errors["Bing"] = error_code(exc)
                failed = True
        if not token and not (os.getenv("BING_AI_CSV") and os.getenv("BING_WEEK_END") == end.isoformat()):
            print("이번 주 공식 지표 입력 없음. 기존 측정값을 유지합니다.")
    for provider, (key, model) in providers.items():
        failed |= probe(provider, key, model, selected, week, lambda: save(path, history))
    save(path, history)
    (output / "report.md").write_text(report(history), encoding="utf-8")
    print(f"{start} ~ {end} 주간 보고서 저장 완료")
    if failed:
        print("일부 수집 실패. 보고서와 history.json에서 확인하세요.", file=sys.stderr)
    return int(failed)


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sitemap", type=Path, help="Production sitemap.xml for preview or probes")
    parser.add_argument("--require-all", action="store_true", help="Require every target to be published")
    parser.add_argument("--collect", action="store_true", help="Collect Google and Bing metrics and current sitemap status")
    parser.add_argument("--gsc-sitemaps", action="store_true", help="Read current Search Console sitemap status only")
    parser.add_argument("--public", action="store_true", help="Check public sitemap and post HTML without credentials")
    parser.add_argument("--probes", action="store_true", help="Run paid web searches for configured models")
    parser.add_argument("--google-ai", type=Path, help="Import a Google generative AI pages CSV offline")
    parser.add_argument("--bing", type=Path, help="Import a Bing Pages CSV offline")
    parser.add_argument("--end", type=date.fromisoformat, help="Sunday ending the reporting week")
    parser.add_argument("--limit", type=int, choices=range(1, 31), default=DEFAULT_LIMIT, metavar="1..30")
    parser.add_argument("--output", type=Path, default=Path("measurement/ai"))
    return parser


if __name__ == "__main__":
    parser = build_parser()
    try:
        sys.exit(main(parser.parse_args()))
    except (ValueError, OSError, ET.ParseError, csv.Error) as error:
        parser.error(str(error))
