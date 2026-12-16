# withgoru 기술 블로그 검색 노출과 AI 인용 개선안

2026년 12월 16일 KST에 [운영 사이트](https://withgoru.github.io/)와 Hugo 프로젝트를 점검했다. GEO는 생성형 검색에서 출처로 인용되는 것, AEO는 사용자의 질문에 직접 답하는 부분을 찾고 이해하기 쉽게 만드는 것을 목표로 한다.

**1~7차 구현과 로컬 검증을 마쳤다.** 기존 글 주소와 목록 순서를 유지했다. 이 문서의 운영 수치는 변경 전 기준이며 아직 배포하지 않았다. 실제 검색 유입과 인용 변화는 [28일 비교](#배포-전후-28일-비교)와 [주간 모니터링](ai-monitoring.md)으로 확인한다.

## 7차 구현 결과

기존 전체 사이트맵과 게시글 RSS를 유지하고 `sitemap-posts.xml`을 추가했다. [등록과 확인 절차](search-console-sitemaps.md)에 운영자 작업을 정리했다. 12월 16일 저녁 운영 점검에서 전체 XML은 62개 URL, 글과 게시글 RSS는 각각 33편이었다. 운영의 `/search/`는 이미 제외돼 있었다.

로컬의 7차 변경 전후 전체 XML과 RSS는 바이트 단위로 동일했다. 12월 15·16·17일의 게시글 전용 XML은 32·33·34편을 포함했다. 전체 XML에서 추출한 게시글 주소·수정일과 일치했다. 배포 검사는 임시 HTTP 서버에서 확인했다. 계정이 필요한 GSC 조회는 모의 응답으로 처리 대기, 다운로드 시각, 목록에 없는 주소, 권한 오류를 검증했다.

## 6차 구현 결과

[주간 수집기](../scripts/ai_monitor.py)는 Google 생성형 검색의 글별 노출·클릭·CTR을 API로 조회한다. Bing은 AI Performance의 페이지별 인용 CSV를 가져온다. OpenAI와 Claude는 웹 검색을 사용한 응답에서 명시적으로 인용된 주소를 추출한다. 전체 사이트 인용률과 질문별 목표 글 인용률을 따로 계산한다.

운영 사이트맵에서 [질문 30개](../scripts/ai_questions.csv)의 대상 글이 모두 공개된 것을 확인했다. [첫 점검 기록](ai-baseline-2026-12-16.md)에 운영 상태와 웹 검색 표본을 남겼다. API 응답 모의 테스트와 임시 데이터로 암호화 및 복원을 검증했다. [주간 워크플로](../.github/workflows/ai-monitor.yml)는 기본적으로 공개 점검만 실행한다. 외부 계정 인증과 유료 API 실행은 아직 진행하지 않았다. [설정과 보고서 해석](ai-monitoring.md)을 참고한다.

## 5차 구현 결과

### 글별 공유 이미지

공개 글 33편에 서로 다른 1200×630 PNG를 생성했다. [이미지 템플릿](../layouts/_partials/seo/social-card.html)은 [Hugo images.Text](https://gohugo.io/functions/images/text/)로 블로그명, 연재명과 순서 또는 카테고리, 제목, 태그와 발행일을 그린다. [나눔고딕 ExtraBold](https://github.com/google/fonts/tree/main/ofl/nanumgothic)와 [라이선스](../assets/social/OFL.txt)를 저장소에 넣어 빌드 중 폰트를 다운로드하지 않는다.

- 글에 `cover.image` 또는 `images`를 지정하면 해당 이미지를 우선한다. 별도 지정이 없으면 본문 SVG 등은 그대로 두고 공유용 PNG를 만든다. 목록과 본문에 썸네일을 추가하지 않는다.
- 긴 제목이 잘리거나 글꼴에서 지원하지 않는 문자가 있으면 Pages CMS의 공유 이미지 제목 또는 TOML의 `socialTitle`에 짧은 제목을 적는다. 글 제목과 URL은 바뀌지 않는다.
- 빌드 결과는 `social/<글 디렉터리명>.<SHA-256>.png`에 있다. 이미지가 바뀌면 주소도 바뀐다. [검사 스크립트](../scripts/check_site.py)는 OG·Twitter·BlogPosting의 첫 이미지 주소와 로컬 파일 유무를 대조한다. 생성 이미지의 PNG 헤더, 가로·세로 크기, 해시, MIME 메타데이터와 대체 텍스트도 확인한다.

Hugo Extended 0.169.0으로 12월 15·16·17일을 재현했다. 공개 글과 자동 생성 이미지가 각각 32·33·34개였다. 16일 빌드에서 HTML 151개, 사이트맵 URL 66개, RSS 94개를 검사했다. 복제한 원고에서 여러 이미지, 직접 지정한 표지, 짧은 제목도 확인했다. 테스트용 PNG의 바이트를 변경하자 해시 검사가 실패했다.

### GTM 이벤트와 집계 범위

[측정 스크립트](../assets/js/measurement.js)는 프로덕션의 홈 첫 화면, 연재 안내와 글에서 기존 GTM의 [데이터 영역](https://developers.google.com/tag-platform/tag-manager/datalayer)에 다음 이벤트를 넣는다. `hugo.toml`의 `params.analytics.contentEvents`를 `false`로 바꾸면 이 스크립트만 꺼진다.

| 이벤트 | 발생 조건 | 해석 |
|---|---|---|
| `blog_content_view` | 페이지를 불러올 때 1회 | 글별 비교에는 `content_type=post`만 사용한다. GA4 기본 페이지 조회와 더하지 않는다. |
| `blog_answer_view` | `h2#answer` 바로 다음 문단이 활성 탭에서 50% 이상 연속 1초 동안 보일 때 페이지당 1회 | 답변을 읽었는지, 정확했는지, 외부에서 인용됐는지는 알 수 없다. |
| `blog_link_click` | 대상 링크 클릭 | `link_kind`로 연재(`series`), 관련 글(`related`), 앞뒤 글(`neighbor`), 목차의 답변 이동(`answer`), 본문의 외부 링크(`reference`)를 구분한다. |

공통 필드는 `content_path`, `content_type`, `content_series`, `referral_group`, `referral_source`다. 리퍼러가 없으면 `unknown`, 같은 출처면 `internal`, 등록한 AI와 검색 도메인은 각각 `ai`, `search`, 나머지는 `other`로 분류한다. 이 이벤트의 추가 필드에는 원본 리퍼러와 검색어, 쿼리 문자열, 클릭한 URL이나 사용자 식별자를 넣지 않는다. AI 앱이 리퍼러를 생략하거나 검색과 AI가 같은 도메인을 쓰면 구별하기 어렵다.

**외부 계정 설정은 아직 적용하지 않았다.** GTM에서 위 필드와 `link_kind`를 데이터 영역 변수로 만들고 맞춤 이벤트 정규식 `^blog_(content_view|answer_view|link_click)$`에 GA4 이벤트 태그를 연결한다. 이벤트 이름은 `{{Event}}`로 전달하고 매개변수는 같은 이름으로 매핑한다. GTM 미리보기와 GA4 DebugView에서 중복 수집 및 동의 설정을 확인한 뒤 게시한다. 보고서에 쓸 매개변수는 [GA4 이벤트 범위 맞춤 측정기준](https://support.google.com/analytics/answer/14239696?hl=ko)으로 등록한다.

로컬 Chromium에서 외부 통신을 차단하고 짧은 노출 제외, 재노출 중복 방지, 링크 유형 5종과 유입 분류를 확인했다. 개발 빌드와 검색 페이지에는 측정 스크립트가 없다. 이 검증은 브라우저의 데이터 영역까지만 포함한다.

### 배포 전후 28일 비교

배포일을 빼고 직전 28일과 다음 날부터 28일간 같은 필터를 적용한다. 각 기간에 맞춰 새 디렉터리로 프로덕션 빌드를 만들고 [비교 도구](../scripts/measure.py)를 실행한다. 아래 두 블록은 각각 해당 시점에 실행한다. Search Console의 페이지별 CSV가 없으면 `--search`와 파일명을 생략한다.

```sh
out=$(mktemp -d)
hugo --environment production --minify --destination "$out"
python3 scripts/measure.py init "$out" measurement/before.csv --search measurement/pages-before.csv
```

```sh
out=$(mktemp -d)
hugo --environment production --minify --destination "$out"
python3 scripts/measure.py init "$out" measurement/after.csv --search measurement/pages-after.csv
python3 scripts/measure.py compare measurement/before.csv measurement/after.csv > measurement/report.md
```

`init`은 공개 글의 대표 URL과 `#answer` 질문을 읽는다. 이미 있는 파일을 덮어쓰지 않는다. `measurement/`는 Git에서 제외했다. 각 CSV를 UTF-8로 저장하고 비교 전에 다음 값을 채운다.

| 입력 열 | 출처와 기준 |
|---|---|
| `impressions`, `clicks` | Search Console의 페이지 CSV에서 대표 URL이 일치하는 행만 가져온다. 한글과 영문 열 이름을 지원한다. 브랜드 검색어 제외 조건을 두 기간에 동일하게 적용한다. |
| `bing_citations` | Bing AI Performance에서 확인한 URL별 인용 횟수 |
| `content_views`, `ai_referrals` | 글별 `blog_content_view` 횟수와 그중 `referral_group=ai`인 횟수 |
| `answer_views` | `#answer`가 있는 글의 `blog_answer_view` 횟수. 해당 문단이 없는 글은 빈칸으로 둔다. |
| `probe_runs`, `probe_citations`, `probe_correct` | 같은 한국어 질문을 매주 같은 서비스에서 실행한 횟수, 대상 URL을 인용한 응답 수, 사전에 정한 기준에 맞는 응답 수. 한 응답에서 같은 글을 여러 번 인용해도 한 건이다. 인용 여부와 정확성은 독립적으로 판단한다. |

**미측정은 빈칸, 실제 0건만 숫자 0으로 기록한다.** 비교 표의 이전·이후·증감은 지표별로 두 기간 모두 측정된 URL만 포함한다. 이후 전체에는 신규 글과 처음 수집한 지표도 포함한다. 비율은 같은 글 집합의 분자 합계를 분모 합계로 나누고 변화량은 퍼센트포인트로 표시한다. 분모가 0이거나 관측값이 없으면 `—`로 표시한다. 배포 이전 이벤트나 질문 기록이 없으면 첫 28일을 기준으로 다음 28일과 비교한다.

## 4차 구현 결과

2026년 12월 16일에 아래 세 글의 도입부와 비교 기준을 수정했다. 발행일과 기존 소제목 앵커 33개를 유지하고 각 글에 `#answer`를 추가했다. 본문 첫 소제목에 질문을 쓰고, 이어지는 첫 문단에서 바로 답한다. 공식 출처는 독자가 근거를 확인할 수 있게 해당 설명 옆에 연결했다.

| 대상 원고 | 선택 기준과 검증 |
|---|---|
| [Git Merge와 Rebase](../content/posts/pro-git-internals-ch3-part3/index.md) | 공유 이력 여부와 fast-forward 조건을 표로 정리했다. Git 2.50.1에서 충돌이 없는 예제의 트리 ID가 같고 커밋 그래프는 다른 것을 확인했다. [Git의 두 Rebase 구현](https://git-scm.com/docs/git-rebase)도 구분했다. |
| [RAG와 파인튜닝](../content/posts/ai-literacy-part4/index.md) | [Microsoft의 선택 기준](https://learn.microsoft.com/en-us/azure/foundry/concepts/retrieval-augmented-generation)을 바탕으로 규정 조회와 문의 분류를 구분했다. 최신 조항이 검색되지 않은 경우와 모델이 예외를 누락한 경우를 따로 진단하는 방법을 추가했다. |
| [Go와 Rust](../content/posts/ai-era-go-and-rust-part1/index.md) | [Go 요청 컨텍스트](https://pkg.go.dev/net/http#NewRequestWithContext)와 [reqwest의 timeout](https://docs.rs/reqwest/latest/reqwest/struct.RequestBuilder.html#method.timeout)을 대조했다. 두 예제 모두 본문 읽기까지 2초로 제한하고 HTTP 2xx를 성공으로 처리한다. Go와 Rust 컴파일러가 없어 실행 결과는 제시하지 않았다. |

### 새 글 작성 방법

`hugo new content posts/<slug>/index.md`를 실행하면 [포스트 전용 템플릿](../archetypes/posts.md)이 적용된다. 일반 페이지에는 별도의 기본 템플릿을 사용한다.

1. `description`에 글에서 다루는 문제와 범위를 쓴다. 제목 아래와 공유 미리보기에 표시된다. [Pages CMS 설정](../.pages.yml)에서는 필수 항목이다.
2. 목록과 사이트 검색에 짧은 결론을 보여 주려면 `summary`를 쓴다. 생략하면 Hugo가 본문에서 자동 발췌한다.
3. 첫 소제목을 `## 실제로 답할 질문은? {#answer}` 형식으로 작성한다. 첫 문장에 판단 기준을 쓰고 예외와 근거를 덧붙인다. 글의 성격에 따라 불필요한 예시 소제목은 지운다.
4. 실습은 확인 환경과 실제 결과를 함께 기록한다. 문서에서 예상할 수 있는 동작은 직접 실행한 결과와 구분한다.

### 확인 범위

Hugo 0.169.0과 0.170.1로 빌드하고 글 목록, 검색 JSON, 본문, RSS와 발행일·수정일을 대조했다. 320px·390px·1280px 너비의 브라우저에서 세 글 모두 목차에서 첫 답변으로 이동했다. 작은 화면에서는 목차를 접고 데스크톱에서는 기존처럼 펼친다. Pages CMS 설정은 YAML을 파싱해 확인했으며 실제 CMS에서 저장 후 재편집하는 과정은 확인하지 않았다.

## 3차 구현 결과

상단의 Series 메뉴와 홈의 주제별 링크에서 [연재 모음](../content/series/_index.md)으로 이동할 수 있다. 각 안내 페이지에는 대상 독자와 읽는 방법, 질문으로 구성한 목차가 있다.

| 연재 | 공개 경로 | 12월 16일 공개 편수 | 예약 포함 |
|---|---|---:|---:|
| [Git 내부 원리](../content/series/git-internals.md) | `/series/git-internals/` | 19 | 19 |
| [AI 리터러시](../content/series/ai-literacy.md) | `/series/ai-literacy/` | 5 | 5 |
| [AI 시대의 Go와 Rust](../content/series/go-and-rust.md) | `/series/go-and-rust/` | 2 | 3 |

제목에 번호가 있는 27편을 연재에 편입했다. Git 명령어 실습 가이드와 브랜칭 전략 비교는 Git 안내 페이지의 별도 학습 자료로 연결했다. 글 하단의 펼침 목차는 현재 편을 표시한다. 연재 글은 연재 순서로, 독립 글은 기존 발행 순서로 이동한다.

‘함께 읽기’는 `Engineering`을 제외한 공통 태그 수가 많은 글을 최대 3편 추천한다. 자기 자신과 같은 연재의 글은 제외하고, 독립 글에서는 앞뒤 이동 링크와 겹치지 않게 한다. 연재 모음과 안내 페이지에는 `CollectionPage`와 `ItemList`를 넣었고 연재 글의 `BlogPosting.isPartOf`는 해당 안내 페이지를 가리킨다.

### 새 연재 글 작성법

Pages CMS 또는 원고의 TOML에 아래 항목을 입력한다. 독립 글은 세 항목을 비워 둔다. 순서는 양의 정수로 지정하고 같은 연재 안에서 중복되지 않게 한다. 질문이 없으면 글 제목을 사용한다.

```toml
series = 'git-internals'
seriesOrder = 20
seriesQuestion = 'Git 객체의 무결성은 어떻게 확인할까?'
```

새 주제를 만들려면 `content/series/<식별자>.md`에 제목, 설명, 정렬 순서인 `weight`와 안내 본문을 작성하고 `.pages.yml`의 연재 선택지에 같은 식별자를 추가한다. 공개할 첫 글을 함께 준비한다. 기존 주제에 글을 추가할 때는 안내 페이지를 직접 수정할 필요가 없다.

### 검증 결과

12월 16일 기준으로 HTML 151개, 공개 글 33편, 사이트맵 URL 66개, RSS 94개를 검사했다. 모든 공개 글에 관련 글이 표시됐다. 연재 안내 페이지 3개는 검색과 `llms.txt`에 포함했고 최신 글, 아카이브, RSS에는 섞이지 않게 했다.

12월 15·16·17일을 각각 재현해 Go와 Rust 목차가 1·2·3편으로 바뀌는 것을 확인했다. 320px, 390px, 1280px 화면에서 홈에서 안내 페이지, 글, 다음 편, 안내 페이지로 돌아오는 경로를 확인했다. 중복 편수와 잘못된 다음 편 링크를 넣은 테스트에서는 각각 Hugo 빌드와 검사 스크립트가 오류를 감지했다.

## 1·2차 구현 결과

2026년 12월 16일 15시 KST를 기준으로 GitHub Actions와 같은 Hugo Extended 0.169.0을 사용했다. 변경 전과 후 모두 글 33편, 목록과 기타 페이지를 포함한 HTML 147개가 대상이다.

| 검증 항목 | 변경 전 | 변경 후 |
|---|---:|---:|
| 첫 페이지를 대표 주소로 지정한 후속 목록 | 17개 | 0개 |
| 텍스트가 없는 목록·아카이브 글 링크 | 350개 | 0개 |
| 미발행 후속 글을 가리키는 본문 링크 | 2개 | 0개 |
| 항목이 한 개인 BreadcrumbList | 7개 | 0개 |
| 소개 페이지와 연결된 BlogPosting 작성자 | 0편 | 33편 |
| 전체 글 RSS 본문에서 상대경로를 쓰는 이미지 | 40개 | 0개 |

**1차**에서 `layouts/_partials/seo/paginator.html`로 목록과 메타데이터의 페이지 계산을 통일했다. 대표 주소, Open Graph, 한국어 대체 주소에 같은 페이지를 지정했다. 제목과 설명은 각각 147개 모두 구분된다. 목록과 아카이브에서 제목 자체를 링크로 만들고, 없는 아이콘 참조를 제거했다. Go와 Rust 1·2편의 후속 글 안내는 공개 상태에 따라 바뀐다.

**2차**에서 홈의 WebSite, 소개의 ProfilePage, 글의 BlogPosting에 동일한 작성자 식별자를 썼다. 개인 기술 블로그라는 소개에 맞춰 발행자도 withgoru 개인으로 설정했다. JSON-LD에는 본문 전체를 중복 삽입하지 않는다. 본문은 기존처럼 HTML과 RSS에 제공한다. Git, ProGit, AI, AILiteracy 태그에는 고유 설명을 추가했다.

### 작성과 운영 방법

- **예약 링크** — `{{< post-link "ai-era-go-and-rust-part3" "3부(#3)" >}}`처럼 글 디렉터리명과 표시 문구를 쓴다. 발행 전에는 ‘공개 예정’ 문구가 나오고 공개 뒤에는 링크가 생긴다. 원고가 없는 경로는 빌드를 실패시킨다.
- **분류 예외** — 글이 두 편 미만이고 별도 설명이나 본문이 없는 분류 67개는 `noindex, follow`이며 사이트맵에서도 제외된다. 검색 유입 통계는 확인하지 못했다. 배포 전 기존 유입이 있는 분류는 `content/tags/<slug>/_index.md` 또는 카테고리의 같은 위치에 고유 설명을 쓰거나 `robotsNoIndex = false`를 지정하면 색인 대상으로 유지할 수 있다.
- **수정일** — 글 본문에 실질적인 변경이 있을 때만 Pages CMS의 본문 수정 일시 또는 TOML의 `lastmod`에 실제 수정 시각을 기록한다. 기존 발행일을 일괄 변경하지 않았다.
- **검증과 배포** — [검사 스크립트](../scripts/check_site.py)는 Python 표준 라이브러리만 사용한다. [워크플로](../.github/workflows/hugo.yml)는 PR에서 일반 빌드와 예약 글을 포함한 별도 빌드를 검사한다. PR에서는 Pages 업로드와 배포를 건너뛴다. 실제 배포 후에는 최신 글의 사이트맵 포함 여부와 HTTP 응답을 최대 6회 확인한다.

### 재현과 검증 범위

```sh
out=$(mktemp -d)
for day in 15 16 17; do
  TZ=Asia/Seoul hugo --environment production --minify \
    --clock "2026-12-${day}T15:00:00+09:00" --destination "$out/$day" &&
    python3 scripts/check_site.py "$out/$day" || exit 1
done
```

세 시점에서 각각 글 32·33·34편과 RSS 93·94·96개를 검사했다. 끊어진 내부 링크와 앵커가 없었고 목록별 글 순서와 개수는 변경 전과 같았다. 390px과 1280px 화면에서 홈, 글 목록 2페이지, 아카이브, 태그 목록, 글 상세를 확인했다. 원고 경로 오타와 변경 전 산출물에서 검사가 실패하는 것도 확인했다.

GitHub Actions의 실제 실행, 배포 후 HTTP 검사, Google 리치 결과 테스트와 검색 유입 분석은 아직 수행하지 않았다.

## 1. 변경 전 점검 범위와 결과

| 항목 | 관측값 | 해석 |
|---|---|---|
| 운영 사이트 | [사이트맵](https://withgoru.github.io/sitemap.xml) URL 59개 중 글 32편. [RSS](https://withgoru.github.io/index.xml)에도 글 32편 | 수집 경로가 열려 있다. 실제 색인 수는 별도 확인이 필요하다. |
| 로컬 프로덕션 빌드 | 원고 34편 중 공개 33편, 예약 1편. 사이트맵 URL 62개에 공개 글 33편 모두 포함 | 운영과 로컬의 공개 시점이 다르다. |
| 글 HTML | 33편 모두 고유한 페이지에 H1 한 개, 설명, 목차 설정, 참고 자료와 외부 링크, 파싱 가능한 BlogPosting이 있다. 25편은 표를 사용한다. | 본문을 정적 HTML로 읽을 수 있다. 기존 콘텐츠 형식을 살릴 가치가 높다. |
| 목록 | 2페이지 이후 17개 모두 첫 페이지를 canonical로 지정한다. 목록과 아카이브의 글 링크 350곳은 앵커 내부가 비어 있다. | 페이지별 주소와 글 제목을 링크에 명시할 필요가 있다. |
| 분류 | 글이 한 편인 태그 66개와 카테고리 1개가 25개 글로 모인다. 사이트맵에서는 제외되지만 HTML은 모두 `index, follow`다. | 한 문서로 연결되는 얇은 분류 페이지가 많다. 예를 들어 GitLab, Gitea, Forgejo 등 6개 태그가 같은 한 편만 보여 준다. |
| 작성자와 이미지 | 33편 모두 작성자는 이름만 있다. 32편은 동일한 기본 PNG를, 한 편은 SVG를 공유 이미지로 사용한다. | 기존 소개 페이지를 작성자 정보와 연결하고 대표 글부터 이미지를 구분할 수 있다. |

운영에서는 홈, 목록, 글, 소개, 크롤링·피드 파일 등을 표본 조회했다. 변경 전 전수 수치는 로컬 브랜치 `docs/post-ai-era-go-and-rust`의 `97f9378`을 Hugo 0.170.1로 빌드한 결과다. 기본 페이지로 이동하는 `/page/1/` 별칭과 404를 제외한 HTML 147개를 검사했다. 검색 도구의 비공개 통계, 실제 인용량, Core Web Vitals는 측정하지 않았다.

## 2. 우선 수정할 두 가지

### 예약 글은 공개된 뒤에만 연결한다

[Go와 Rust 1편](https://withgoru.github.io/posts/ai-era-go-and-rust-part1/)의 2편과 3편 링크는 점검 당시 모두 HTTP 404였다. 2편의 예약 시각은 12월 16일 09시로 이미 지났고 3편은 17일 09시다. [원격 main에 세 편이 병합](https://github.com/withgoru/withgoru.github.io/commit/7536148e9da1b329db93562334ceb17490291b25)됐고 [예약 실행](https://github.com/withgoru/withgoru.github.io/actions/runs/49538869290)에서 성공 상태도 확인했으나, 2편이 운영에 반영되지 않은 원인은 확정되지 않았다.

| Hugo 빌드 기준 시각(KST) | 공개 글 | 사이트맵 URL | 본문에서 미발행 글로 가는 링크 |
|---|---:|---:|---|
| 12월 15일 15시 | 32 | 59 | 1편에서 2·3편으로 2개 |
| 12월 16일 점검 시점 | 33 | 62 | 1·2편에서 3편으로 2개 |
| 12월 17일 09시 01분 | 34 | 65 | 0개 |

변경 전 15일 기준 빌드의 사이트맵은 운영에서 받은 파일과 바이트 단위로 일치했다.

- **발행 처리** — `content/posts/ai-era-go-and-rust-part1/index.md` 141–142행과 2편 188행의 고정 링크를 공통 shortcode로 교체한다. 현재 빌드의 공개 글 목록에서 대상을 찾을 때만 링크를 만들고, 예정 글은 ‘3편 공개 예정’으로 표시한다. 잘못 입력한 경로를 숨기지 않도록 CI에서 원고 존재 여부도 확인한다.
- **배포 확인** — `.github/workflows/hugo.yml`의 빌드 단계에서 공개 글 URL 목록을 기록한다. 배포 후 최신 글과 사이트맵을 재시도하며 대조한다. 누락 시 빌드 시각, 배포 커밋, 산출물, 운영 응답 순으로 확인한다. 예약 글을 일찍 공개하는 설정 변경은 피한다.
- **완료 기준** — 발행 전후 모두 없는 페이지로 향하는 내부 링크가 0개이고, 공개된 글은 사이트맵과 운영 본문 양쪽에서 확인된다.

### 각 목록에 실제 주소와 글 제목 링크를 준다

[홈 2페이지](https://withgoru.github.io/page/2/)는 `/`, [글 목록 2페이지](https://withgoru.github.io/posts/page/2/)는 `/posts/`를 canonical과 `og:url`로 출력한다. 서로 다른 글 목록을 같은 문서로 해석할 여지가 있다. [Google 페이지네이션 지침](https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading)은 각 페이지가 자기 주소를 지정하도록 권한다.

1. `layouts/list.html`의 글 선택과 `.Paginate` 호출을 공통 partial로 옮긴다. `layouts/_partials/head.html`과 목록 본문이 동일한 컬렉션을 사용하게 한다. [Hugo는 최초 페이지네이션 호출을 캐시](https://gohugo.io/templates/pagination/)하므로 head에서 먼저 기본 `.Paginator`를 호출하면 현재 홈의 필터가 무시될 수 있다.
2. 실제로 페이지를 나누는 홈·섹션·분류별 목록에만 적용한다. 2페이지부터 paginator의 URL을 절대 주소로 변환해 canonical과 OG에 반영한다. 첫 페이지와 일반 글의 기존 주소는 유지한다. `hreflang`도 함께 검증한다.
3. `layouts/list.html` 94행과 `layouts/archives.html` 72행의 빈 링크를 제목을 감싼 링크로 바꾼다. 기존 카드 클릭 영역은 CSS로 유지하고 키보드 포커스와 텍스트 선택을 확인한다. [Google의 링크 작성 지침](https://developers.google.com/search/docs/crawling-indexing/links-crawlable)을 따른다.
4. **완료 기준** — 목록 17개에서 대표 주소 불일치 0건, 빈 글 링크 0건. 페이지별 글 순서와 개수, 이전·다음 이동이 수정 전과 같다.

## 3. 주제와 작성자를 명확히 연결한다

### 주제별 안내 페이지와 분류 정책

- 홈 제목 후보는 **withgoru | Git 내부 원리와 AI 엔지니어링**이다. 현재 영어 직함 아래에 한국어로 독자와 주제를 설명하고, **Git 내부 원리**, **AI 리터러시**, **AI 시대의 Go와 Rust** 안내 페이지로 연결한다.
- `content/series/` 아래에 각 연재의 대상 독자, 선수 지식, 읽는 순서, 질문별 바로가기를 둔다. 글에는 `series`와 `seriesOrder`를 추가한다. PaperMod의 `extend_post_content.html` 확장 지점에서 같은 연재의 공개 글만 골라 목차와 앞뒤 편을 연결한다. 홈과 아카이브의 `mainSections`는 `posts`로 명시해 안내 페이지가 최신 글에 섞이지 않게 한다.
- `layouts/sitemap.xml`과 `layouts/_partials/head.html`에서 색인 판단 규칙을 공유한다. 글 한 편에 소개도 없는 분류는 `noindex, follow` 후보로 두고 검색 유입이나 고유 설명이 있는 분류는 유지한다. 실제 색인 변경 전에 Search Console에서 기존 유입을 확인한다. 사이트맵 제외만으로는 색인이 차단되지 않는다.
- 로컬 HTML 107개가 사이트 설명을 공유한다. 주요 분류부터 `content/tags/<slug>/_index.md`에 어떤 문제를 다루는지 직접 쓴다. 목록 제목에 태그·카테고리 구분과 페이지 번호를 표시한다.

### 작성자, 수정일, 대표 이미지

- `layouts/_partials/templates/schema_json.html`에서 홈은 `WebSite`, 소개는 기존 `ProfilePage`, 글은 기존 `BlogPosting`을 사용한다. 소개의 인물과 글의 `author`에 같은 `@id`인 `https://withgoru.github.io/about/#person`과 `url`인 `https://withgoru.github.io/about/`를 부여한다. 본문 작성자 이름도 소개로 연결한다. 실명과 활동명은 소개 페이지 표기와 맞추고 발행 주체가 개인인지 조직인지는 실제 운영 방식에 맞춘다. [Google Article 가이드](https://developers.google.com/search/docs/appearance/structured-data/article)
- `BreadcrumbList` 7개는 항목이 하나뿐이다. 홈과 현재 페이지를 포함해 실제 탐색 경로를 만들거나 적절한 경로가 없으면 생략한다. [Google은 최소 두 항목을 요구한다.](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb)
- 33편 모두 발행일과 수정일이 같다. `.pages.yml`과 `archetypes/default.md`에 선택 필드 `lastmod`를 두고, 실질적인 내용을 고친 경우에만 화면·JSON-LD·사이트맵에 같은 수정일을 반영한다. [사이트맵 수정일 기준](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
- 글 제목과 연재 정보를 활용해 1200×630 PNG를 생성한다. 핵심 도표를 공유하려면 표지를 직접 지정한다. 배포 후 대표 이미지 URL의 실제 응답을 확인한다.
- 운영 RSS에 포함된 글 이미지 39개가 모두 상대경로다. `layouts/rss.xml`에서 글 주소를 기준으로 이미지와 내부 링크를 절대 URL로 변환하고 피드 리더로 확인한다. `head.html` 101행의 `/safari-pinned-tab.svg`는 운영에서도 404이므로 파일을 제공하거나 링크를 제거한다.

## 4. 질문에 바로 답하고 근거를 가까이 둔다

첫 실험은 **Rebase와 Merge**, **RAG와 파인튜닝**, **Go와 Rust 선택 기준** 세 글로 제한한다. 기존 [training과 learning 글](https://withgoru.github.io/posts/ai-training-vs-learning/)의 세 줄 요약을 참고한다. 질문, 직접적인 답, 적용 조건과 예외를 독자가 볼 수 있는 본문에 쓴다. 모든 글에 같은 FAQ를 붙일 필요는 없다.

**[Git Rebase 글](https://withgoru.github.io/posts/pro-git-internals-ch3-part3/)의 도입부 예시**

> **Git에서 merge와 rebase는 언제 선택할까?**
>
> 동료가 이미 내 커밋을 기반으로 작업하고 있다면 merge로 기존 이력을 유지하는 편이 안전하다. 아직 공유하지 않은 작업을 최신 기준 브랜치 위에 정리하려면 rebase가 적합하다. rebase는 변경을 다시 적용하면서 커밋 ID가 달라질 수 있다.
>
> [Pro Git 3.6의 리베이스 설명](https://git-scm.com/book/en/v2/Git-Branching-Rebasing)

기존 ‘지난 글’ 안내는 답 아래로 옮긴다. 비교표에 **선택 조건·추천·예외**를 넣고, 실습에는 테스트한 버전과 실행 결과를 함께 둔다. 독자가 재현한 결과와 공식 문서의 설명, 작성자의 의견을 구분할 수 있게 쓴다. 긴 글은 핵심 절에 고정 앵커를 부여하고 이미 공개된 앵커를 유지한다.

`archetypes/posts.md`와 `.pages.yml`에 같은 작성 항목을 제공한다. PaperMod가 설명을 제목 아래에도 노출하므로 첫 단락과 문장이 반복되지 않게 한다.

현재 [robots.txt](https://withgoru.github.io/robots.txt)는 검색 크롤러를 허용하며 [llms.txt](https://withgoru.github.io/llms.txt)는 이미 생성된다. [Google은 생성형 검색에 별도 AI 파일을 요구하지 않으며 llms.txt를 사용하지 않는다.](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) 이 파일의 확장은 후순위다. [OpenAI의 검색용 OAI-SearchBot과 학습용 GPTBot 정책은 독립적](https://developers.openai.com/api/docs/bots)이다. 검색 접근은 유지하고 학습 허용 여부는 운영 정책으로 결정한다.

## 5. 실행 순서와 평가

| 순서 | 작업 단위 | 검증 방법 |
|---|---|---|
| 1차 | 예약 링크, 배포 확인, 페이지별 대표 주소, 제목 링크 | PR에서 배포 없이 두 시점으로 빌드한다. 내부 경로와 앵커, canonical, sitemap, JSON-LD를 검사하고 배포 후 운영 URL을 확인한다. |
| 2차 | 작성자 연결, 탐색 경로, 분류 정책, RSS | [리치 결과 테스트](https://search.google.com/test/rich-results)로 글·소개·목록을 표본 검사한다. 사이트맵에 noindex와 404 URL이 없는지 확인한다. |
| 3차 | 연재 안내 페이지와 관련 글 연결 | 예약 발행 전후의 목차, 이전·다음 편, 추천 글과 구조화 데이터를 대조한다. |
| 4차 | 글 작성 템플릿과 대표 글 3편의 도입부·출처 개선 | 기존 앵커 유지와 답변 노출을 확인한다. 배포일부터 비슷한 주제의 미변경 글도 함께 추적한다. |
| 5차 | 대표 이미지 자동화와 성과 측정 | OG·Twitter·JSON-LD의 이미지 일치 여부를 검사하고 아래 지표를 비교한다. |
| 6차 | AI 검색과 인용 주간 모니터링 | Google과 Bing 공식 지표를 분리하고 모델과 유효 질문 세트가 같은 주의 표본 인용률을 비교한다. |
| 7차 | 게시글 전용 XML과 GSC 상태 추적 | 배포 시 XML·RSS·robots.txt와 최신 글을 검사하고 GSC 다운로드와 처리 대기를 주간 보고서에 기록한다. |

변경 전 28일을 기준으로 배포 후 28일과 비교하고, 표본이 작으면 관찰 기간을 늘린다. Search Console에서는 글별 색인 여부, Google이 선택한 대표 URL, 비브랜드 검색어의 노출·클릭·CTR을 기록한다. [네이버 서치어드바이저](https://searchadvisor.naver.com/guide/request-feed)에서 사이트맵과 RSS 제출 상태를 확인한다. [Bing Webmaster Tools의 AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/)에서는 지원 서비스의 인용 URL과 횟수를 본다.

같은 한국어 질문을 정해 매주 서비스명·날짜·인용 URL·답변 정확성을 기록한다. AI 서비스의 추천 유입은 실제 클릭만 나타내므로 인용 횟수와 분리한다. 검색 순위나 인용 증가를 보장할 수 없으며 기술 오류 해소와 노출 성과를 따로 평가한다.
