# AI 검색 노출과 인용 모니터링

[주간 워크플로](../.github/workflows/ai-monitor.yml)는 `main` 반영 후 목요일 11시 17분 KST에 인증 없이 운영 사이트를 점검하고 Actions 실행 요약에 공개 결과만 표시한다. 별도 수집을 켜면 지난 월요일부터 일요일까지의 공식 지표를 먼저 가져온다. 유료 표본 검사는 모델을 설정한 경우에만 실행한다.

## 기존 데이터 없이 시작하기

```sh
python3 scripts/ai_monitor.py --public
cat measurement/ai/report.md
```

공개 사이트맵에서 글 수와 평가 대상 수를 확인하고 대표 글 세 편의 HTTP 응답, 대표 주소와 `#answer` 소제목을 점검한다. [첫 점검 기록](ai-baseline-2026-12-16.md)은 배포 전 기준이다. 계정 데이터가 없으면 공식 지표와 API 표본은 미측정으로 남는다. `--collect`도 입력이 없는 주에는 이전 측정값을 보존하고 새 수치를 채우지 않는다.

## 공식 지표가 생긴 뒤 가져오기

Google 인증이 연결되면 현재 주차 `--collect`에서 [사이트맵 제출·다운로드 상태](search-console-sitemaps.md)도 조회한다. 이 상태는 생성형 검색의 노출·클릭 통계와 별도로 기록한다.

Google Search Console의 **생성형 AI 기능 검색 실적**에서 페이지별 CSV를, Bing Webmaster Tools의 **AI Performance → Citations & Pages → Pages**에서 페이지별 CSV를 내보낸다. 두 보고서에서 같은 월요일~일요일을 선택한다. 일반 검색 CSV도 열 이름이 같을 수 있으므로 보고서 종류를 확인한다. 아래 예시는 2026년 12월 7~13일 집계다.

```sh
python3 scripts/ai_monitor.py --end 2026-12-13 \
  --google-ai measurement/google-ai.csv --bing measurement/bing-ai.csv
cat measurement/ai/report.md
```

한쪽 CSV만 있으면 다른 옵션을 생략한다. 같은 주차에 다시 가져오면 해당 출처만 갱신한다. 이 명령은 외부 API를 호출하지 않는다. 집계 기간은 CSV에서 검증할 수 없으므로 실제 종료일을 `--end`에 지정한다.

첫 표본은 [Git Merge와 Rebase](https://withgoru.github.io/posts/pro-git-internals-ch3-part3/), [RAG와 파인튜닝](https://withgoru.github.io/posts/ai-literacy-part4/), [Go와 Rust](https://withgoru.github.io/posts/ai-era-go-and-rust-part1/)다. 세 응답이 모두 유효하면 한 건당 약 33.3%p가 바뀐다. 초기 결과는 수집과 인용 판정이 잘 동작하는지 확인하는 용도로 사용한다.

## 측정 범위

| 출처 | 보고서 지표 | 주의점 |
|---|---|---|
| [Google Search Console API](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) | Google 웹 검색의 생성형 AI 기능에 노출된 글의 노출·클릭·CTR | `type=web`, `scope=generativeAi`, `dimensions=["page"]`, `dataState=final`을 사용한다. CTR은 반환된 글의 클릭 합계를 노출 합계로 나눈다. 일반 검색 집계에 더하면 중복된다. |
| [Bing Webmaster Tools](https://www.bing.com/webmasters/help/ai-performance-9f8e7d6c) | 지원 서비스의 글별 출처 인용 횟수 | AI Performance에서 Pages CSV를 직접 내려받는다. 클릭하지 않은 인용도 포함될 수 있다. |
| [OpenAI Responses](https://developers.openai.com/api/docs/guides/tools-web-search) | 웹 검색 답변의 `url_citation` | 검색 도구가 읽은 페이지 목록과 본문에 적힌 일반 URL은 제외한다. |
| [Claude Messages](https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool) | 웹 검색 답변의 `web_search_result_location` | 검색 도구가 오류를 반환하거나 답변이 중단되면 실패로 기록한다. |

[한국어 질문 30개](../scripts/ai_questions.csv)는 브랜드명과 대상 글 주소를 모델에 전달하지 않는다. [운영 사이트맵](https://withgoru.github.io/sitemap.xml)에 있는 글만 선택한다. 두 서비스의 질문과 검색 지시는 같지만 서비스와 모델별로 집계한다.

- **사이트 인용률**은 유효 응답 중 `withgoru.github.io`를 한 번 이상 인용한 비율이다. 홈이나 연재 안내도 포함한다.
- **목표 글 인용률**은 유효 응답 중 사전에 지정한 해당 글을 인용한 비율이다. 추적 쿼리, 앵커, 끝 슬래시, `index.html` 차이는 무시한다. 같은 답변에서 여러 번 인용해도 한 건이다.
- **유효 응답**은 검색을 수행하고 답변을 완료한 경우다. 인용이 없으면 0건으로 세고 검색 미실행, 실패, 미측정은 분모에서 제외한다. 유효 응답이 없거나 공식 데이터가 비었다면 `—`로 표시한다.
- **추이**는 모델명, 유효 질문 세트의 식별값, 유효 응답 수가 같은 주끼리 비교한다. 30건이면 한 건이 약 3.3%p다. 표본으로 전체 사용자의 인용 빈도나 답변 정확성을 추정하기 어렵다. 블로그 방문은 [GTM 유입 지표](seo-geo-aeo-audit.md#gtm-이벤트와-집계-범위)에서 따로 본다.

## 비용 없이 먼저 확인하기

Python 3.11 이상에서 표준 라이브러리만 사용한다. 저장소 루트에서 실행한다. 아래 명령은 공개 사이트맵만 내려받고 유료 API를 호출하지 않는다.

```sh
mkdir -p measurement
curl -fsSL https://withgoru.github.io/sitemap.xml -o measurement/site.xml
python3 scripts/ai_monitor.py --sitemap measurement/site.xml --require-all
python3 -m unittest discover -s scripts
```

`--require-all`은 30편의 공개 여부를 검사하고 기본 표본 3개를 출력한다. CSV 앞에서부터 지정한 수만큼 먼저 고른 뒤 미공개 글을 제외하므로 표본에서 빠진 글을 다른 글로 대체하지 않는다. PR 검사는 예약 글을 포함한 Hugo 빌드로 질문과 글 경로를 대조한다.

## GitHub Actions 설정

저장소의 Settings → Secrets and variables → Actions에서 사용할 출처만 설정한다. 키나 암호는 **Secrets**, 그 외 설정은 **Variables**에 넣는다. 수집기에서 발급받은 토큰, 응답 전문, 원본 검색 CSV를 결과 파일에 쓰지 않는다.

| 항목 | Secrets | Variables |
|---|---|---|
| 공통 | `AI_REPORT_PASSPHRASE` | `AI_MONITOR_ENABLED=true`, 선택 항목 `AI_MONITOR_LIMIT` |
| Google | 없음 | `GSC_WIF_PROVIDER`, `GSC_SERVICE_ACCOUNT`, 선택 항목 `GSC_PROPERTY` |
| Bing | `BING_AI_CSV` | `BING_WEEK_END` |
| OpenAI | `AI_MONITOR_OPENAI_KEY` | `AI_MONITOR_OPENAI_MODEL` |
| Claude | `AI_MONITOR_ANTHROPIC_KEY` | `AI_MONITOR_ANTHROPIC_MODEL` |

1. **암호**는 무작위로 길게 생성해 암호 관리자에도 보관한다. 이전 결과를 복원할 때 같은 암호가 필요하다.
2. **Google**은 Google Cloud에서 Search Console API와 IAM Service Account Credentials API를 사용 설정하고, Search Console의 대상 속성에 서비스 계정 이메일을 읽기 가능한 사용자로 추가한다. [Google 인증 액션의 Workload Identity Federation 설정](https://github.com/google-github-actions/auth#setup)을 따라 GitHub OIDC 공급자의 접근을 해당 저장소와 `refs/heads/main`으로 제한한다. 서비스 계정에 대한 `roles/iam.workloadIdentityUser`를 해당 주체에 부여한다. 공급자 전체 리소스 이름과 서비스 계정 이메일을 위 변수에 지정한다. 기본 속성은 `https://withgoru.github.io/`다. [생성형 검색 데이터](https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms)는 2026년 5월 18일부터 제공된다.
3. **Bing**은 AI Performance → Citations & Pages → Pages에서 해당 월~일을 선택하고 추가 필터 없이 UTF-8 CSV로 내보낸다. 비밀값에는 파일 내용, 변수에는 종료 일요일을 `YYYY-MM-DD`로 지정한다. 날짜가 다르면 건너뛴다. 매주 새 파일이 필요하다. 열 이름이 다르면 URL 열과 인용 수 열을 각각 `URL`, `Citations`로 바꾼다. 원본의 기간은 직접 확인한다.
4. **표본 검사**는 사용하는 서비스에만 웹 검색을 지원하는 모델 ID와 키를 함께 지정한다. 모델 변수를 모두 비우면 공식 지표만 수집한다. 기본값은 서비스당 대표 질문 3개다. 두 서비스 모두 켜면 한 번에 최대 6개 답변을 요청한다. 필요할 때만 `AI_MONITOR_LIMIT`으로 1~30개 범위에서 조정한다. 요청별 웹 검색은 최대 1회, 출력 토큰은 최대 1,500개로 설정했다. 검색과 토큰 비용이 발생할 수 있다. 오류 재시도나 모델 변경 시 추가 과금될 수 있다.
5. **실행**은 설정을 마친 뒤 `main`에서 `AI_MONITOR_ENABLED=true`로 켜고 Actions → Weekly AI visibility → Run workflow로 확인한다. 출처를 하나 이상 지정한다. 변수를 생략하면 공개 점검만 실행하고 `false`이면 모든 점검을 중단한다.

### 결과 확인과 재실행

Actions 실행 화면에서 `ai-weekly` 아티팩트를 받아 ZIP을 푼 뒤 아래 명령으로 복호화한다. `measurement/`는 Git에서 제외되며 Hugo의 배포 경로 밖에 있다. 로컬 파일과 섞이지 않도록 매번 새 폴더에 푼다.

```sh
mkdir -p measurement
out=$(mktemp -d measurement/report.XXXXXX)
gpg --decrypt ai-report.tar.gz.gpg | tar -xzf - -C "$out"
cat "$out/report.md"
```

`report.md`에는 주차별 추이, 글별 공식 지표, 질문별 인용 글과 오류가 있다. `history.json`에는 실행 시각, 질문, 응답 모델명, 인용된 블로그 글 경로와 출처 개수가 남는다. 다음 실행은 만료되지 않은 최신 암호화 아티팩트에서 이력을 복원한다. 보존 기간 설정은 90일이다. 장기간 중단하거나 암호를 바꾸기 전에는 별도로 백업한다.

같은 주차·모델·글의 성공 결과가 있으면 재호출하지 않는다. 인증 오류나 요청 제한, 연속 실패 3회가 발생하면 해당 서비스의 남은 질문을 중지한다. 일부 수집이 실패하면 워크플로는 실패로 표시되고 기록된 결과는 암호화해 보관한다. 이력이 만료되거나 작업이 강제 취소되면 다음 실행에서 요청이 반복될 수 있다.

## 로컬에서 선택적으로 수집하기

공식 지표는 환경변수 `GSC_ACCESS_TOKEN`(범위 `https://www.googleapis.com/auth/webmasters.readonly`) 또는 `BING_AI_CSV`와 `BING_WEEK_END`로 수집한다. 아래 명령은 유료 API 키가 이미 설정돼 있어도 표본 검사를 실행하지 않는다.

```sh
python3 scripts/ai_monitor.py --collect
```

유료 표본 검사는 `OPENAI_API_KEY`와 `OPENAI_MODEL`, `ANTHROPIC_API_KEY`와 `ANTHROPIC_MODEL` 중 사용할 서비스만 환경변수로 설정한다. 아래 명령은 설정된 API에 세 질문을 실제로 전송한다.

```sh
python3 scripts/ai_monitor.py --probes --sitemap measurement/site.xml
```

결과는 `measurement/ai/`에 저장된다. `--output`으로 기존에 복호화한 폴더를 지정할 수도 있다. 인자 없이 실행하면 기존 이력에서 보고서만 재생성한다. Google만 설정하면 `--collect --end YYYY-MM-DD`로 과거 일요일까지의 주간 데이터를 가져올 수 있다. 표본 검사는 과거 시점으로 소급하지 않는다.
