"""Read official metrics and explicit web citations. Never fetch model-provided URLs."""

import csv
import io
import json
import re
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from sitemaps import SUBMISSIONS

SITE = "https://withgoru.github.io/"
INSTRUCTION = "웹 검색을 한 번 사용해 한국어로 간단히 답하고 근거가 된 웹 문서를 인용하세요.\n"


def post(url, body, headers):
    request = Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    with urlopen(request, timeout=75) as response:
        return json.load(response)


def on_site(url):
    parsed = urlsplit(url)
    return parsed.scheme in ("https", "http") and parsed.netloc.lower() == urlsplit(SITE).netloc


def site_path(url):
    if not on_site(url):
        return None
    path = urlsplit(url).path.removesuffix("/index.html").rstrip("/") + "/"
    return path if re.fullmatch(r"/posts/[a-z0-9-]+/", path) else None


def gsc_url(prop):
    return "https://www.googleapis.com/webmasters/v3/sites/" + quote(prop, safe="")


def google_sitemaps(token, prop):
    request = Request(gsc_url(prop) + "/sitemaps", headers={"Authorization": "Bearer " + token})
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    records = {item["path"]: item for item in result.get("sitemap", [])}
    fields = ("lastSubmitted", "lastDownloaded", "isPending", "type", "errors", "warnings")
    observed = {}
    for name in SUBMISSIONS:
        item = records.get(SITE + name)
        if item is not None:
            observed[name] = {key: item[key] for key in fields if key in item}
    return observed


def google(token, prop, start, end):
    url = gsc_url(prop) + "/searchAnalytics/query"
    body = {"startDate": start, "endDate": end, "type": "web", "scope": "generativeAi",
            "dimensions": ["page"], "dataState": "final", "rowLimit": 25000, "startRow": 0}
    pages = {}
    while True:
        rows = post(url, body, {"Authorization": "Bearer " + token}).get("rows", [])
        for row in rows:
            path = site_path(row["keys"][0])
            if path:
                page = pages.setdefault(path, {"clicks": 0, "impressions": 0})
                for key in page:
                    page[key] += int(row[key])
        if len(rows) < body["rowLimit"]:
            return pages
        body["startRow"] += len(rows)


def bing(text):
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    names = {k.strip().lower(): k for k in reader.fieldnames or []}
    url = next((names[k] for k in ("url", "page", "pages", "page url", "cited page", "페이지") if k in names), None)
    count = next((names[k] for k in ("citations", "total citations", "citation count", "인용", "인용 수", "인용 횟수") if k in names), None)
    if not url or not count:
        raise ValueError("Bing Pages CSV에 URL과 Citations 열이 필요합니다.")
    pages = {}
    for row in reader:
        path = site_path((row[url] or "").strip())
        if not path:
            continue
        value = (row[count] or "").strip()
        if path in pages or None in row or not re.fullmatch(r"[0-9]+|[0-9]{1,3}(,[0-9]{3})+", value):
            raise ValueError(f"Bing CSV {reader.line_num}행 중복 주소 또는 잘못된 인용 수")
        pages[path] = int(value.replace(",", ""))
    return pages


def openai(key, model, question):
    result = post("https://api.openai.com/v1/responses", {
        "model": model, "store": False, "input": INSTRUCTION + question,
        "tools": [{"type": "web_search"}], "tool_choice": "required",
        "max_tool_calls": 1, "max_output_tokens": 1500,
    }, {"Authorization": "Bearer " + key})
    items = result["output"]
    searched = any(i["type"] == "web_search_call" and i.get("status") == "completed" for i in items)
    texts = [part for item in items if item["type"] == "message" for part in item["content"]
             if part["type"] == "output_text" and part.get("text")]
    if result.get("status") != "completed" or not searched or not texts:
        raise ValueError("incomplete search")
    return result["model"], {a["url"] for t in texts for a in t.get("annotations", [])
                             if a["type"] == "url_citation"}


def anthropic(key, model, question):
    result = post("https://api.anthropic.com/v1/messages", {
        "model": model, "max_tokens": 1500,
        "messages": [{"role": "user", "content": INSTRUCTION + question}],
        "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}],
    }, {"x-api-key": key, "anthropic-version": "2023-06-01"})
    searches = [item["content"] for item in result["content"] if item["type"] == "web_search_tool_result"]
    texts = [item for item in result["content"] if item["type"] == "text" and item.get("text")]
    if (result.get("stop_reason") != "end_turn" or not texts or not searches
            or not all(isinstance(s, list) for s in searches)):
        raise ValueError("incomplete search")
    return result["model"], {a["url"] for t in texts for a in t.get("citations") or []
                             if a["type"] == "web_search_result_location"}
