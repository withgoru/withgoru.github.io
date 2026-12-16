# Google Search Console 사이트맵 등록과 확인

## 1. 지금 확인할 항목

1. [Search Console 사이트맵 보고서](https://search.google.com/search-console/sitemaps?resource_id=https%3A%2F%2Fwithgoru.github.io%2F)를 연다. 왼쪽 위 속성이 `https://withgoru.github.io/`인지 확인한다. 제출에는 해당 속성의 소유자 권한이 필요하다.
2. 기존 `sitemap.xml`을 유지한다. 해당 행을 클릭해 **마지막으로 읽은 날짜**, **상태**, **발견된 페이지 수**를 적어 둔다. 오류 이름을 눌러 상세 사유까지 확인한다.
3. 오류가 난 행에서 정확한 URL을 복사해 상단 **URL 검사 → 실제 URL 테스트**를 실행한다. 페이지 가용성에서 크롤링 허용 여부와 페이지 가져오기 성공 여부를 확인한다. [직접 조치 보고서](https://search.google.com/search-console/manual-actions?resource_id=https%3A%2F%2Fwithgoru.github.io%2F)도 확인한다.
4. **색인 생성 → Sitemaps → 새 사이트맵 추가**에서 `posts/index.xml`을 한 번 제출한다. 앞에 도메인이 표시된다면 경로만 입력한다. [글 전용 RSS](https://withgoru.github.io/posts/index.xml)는 Google에서 지원하는 [RSS 2.0 형식](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap?hl=ko)이다.

기존 URL을 삭제하거나 `?v=1`을 붙일 필요는 없다. 오류 원인을 수정한 뒤에는 같은 주소로 다시 제출할 수 있다. [Google의 사이트맵 보고서 도움말](https://support.google.com/webmasters/answer/7451001?hl=ko)

## 2. 새 버전 배포 후

1. [GitHub Actions 배포 기록](https://github.com/withgoru/withgoru.github.io/actions/workflows/hugo.yml)에서 새 버전의 배포와 마지막 검증 단계가 모두 성공했는지 확인한다.
2. [robots.txt](https://withgoru.github.io/robots.txt)에 두 XML 주소가 보이고 [게시글 전용 XML](https://withgoru.github.io/sitemap-posts.xml)이 열리면 GSC에 `sitemap-posts.xml`을 추가한다. 404가 보이면 배포부터 확인한다.
3. 아래 세 항목의 마지막 읽기와 오류를 각각 비교한다. 동일한 글이 여러 파일에 들어가므로 발견된 페이지 수를 합산하지 않는다. 제목과 URL이 바뀌지 않은 실제 글 한 편도 별도로 URL 검사한다.

| 경로 | 포함 범위 | 2026-12-16 16시 KST 기준 로컬 빌드 |
|---|---|---:|
| `sitemap.xml` | 전체 색인 대상 | 66개 |
| `sitemap-posts.xml` | 공개된 색인 대상 글만 | 33개 |
| `posts/index.xml` | 게시글 RSS | 33개 |

### 결과 해석

| 관찰 | 다음 확인 |
|---|---|
| 실제 URL 테스트에서 실패 | GSC에 입력된 URL, HTTP 상태, 리디렉션, 크롤링 허용 여부를 확인한다. |
| 기존 XML만 실패 | 기존 XML의 마지막 읽기와 상세 사유를 다른 두 주소와 비교한다. 이 결과만으로 특정 파일명이나 호스팅 문제를 확정할 수 없다. |
| 실제 URL 테스트는 성공하고 GSC에서 계속 가져오기 실패 | 직접 조치 여부를 확인하고, 검사 시각과 오류 상세를 보관한다. Google은 일시적 장애나 낮은 크롤링 수요도 원인으로 안내한다. |
| 성공이나 글이 검색에 안 보임 | URL 검사에서 해당 글의 색인 상태와 Google이 선택한 대표 URL을 확인한다. |

## 3. 자동 검사

[Hugo 설정](../hugo.toml)에 홈의 별도 XML 출력을 추가했다. [두 XML의 공통 템플릿](../layouts/_partials/seo/urlset.xml)은 색인 가능 조건과 수정일을 공유한다. [검증 스크립트](../scripts/sitemaps.py)는 빌드와 배포 후 모두 다음 항목을 검사한다.

- 표준 XML 네임스페이스와 같은 사이트의 절대 주소, 중복 URL 유무
- 전체 XML에서 게시글만 추린 결과와 게시글 전용 XML의 URL·수정일 일치 여부
- 게시글 RSS 2.0의 누락·중복 여부와 `robots.txt`의 두 XML 선언 및 접근 규칙

배포 후에는 쿼리 없는 원본 URL에서 리디렉션 없이 HTTP 200과 올바른 콘텐츠 유형이 반환되는지 확인한다. 빌드 시점의 전체 XML 해시를 비교하고 최신 글도 열어 본다. CDN 반영 지연을 고려해 최대 6회 시도한다. 주간 공개 점검은 해시 비교 없이 운영 URL을 확인한다. 이 검사는 GSC의 실제 다운로드 성공을 보증하지 않는다.

```sh
out=$(mktemp -d)
hugo --environment production --minify --destination "$out"
python3 scripts/check_site.py "$out"
python3 -m unittest discover -s scripts
# 새 XML 배포 후 운영 검사
python3 scripts/sitemaps.py
```

## 4. GSC 상태를 주간 보고서에 연결하기

수동 제출과 공개 점검은 이 설정 없이 가능하다. Google 계정의 다운로드·처리 기록을 자동으로 읽으려면 다음 항목을 설정한다.

1. [Google Cloud 콘솔](https://console.cloud.google.com/)에서 사용할 프로젝트를 선택한다. Search Console API와 IAM Service Account Credentials API를 사용 설정하고 전용 서비스 계정을 만든다.
2. GSC 속성의 **설정 → 사용자 및 권한 → 사용자 추가**에서 서비스 계정 이메일에 읽기 권한을 준다. [사용자 관리 안내](https://support.google.com/webmasters/answer/7687615?hl=ko)
3. [Google Cloud의 GitHub Actions 연동 안내](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)를 따라 Workload Identity 풀과 GitHub OIDC 공급자를 만든다. 신뢰 범위를 이 저장소와 `refs/heads/main`으로 제한하고 해당 주체가 서비스 계정을 사용할 수 있도록 `roles/iam.workloadIdentityUser`를 부여한다. JSON 키 파일을 저장소에 넣지 않는다.
4. GitHub 저장소의 [Variables](https://github.com/withgoru/withgoru.github.io/settings/variables/actions)에 `GSC_WIF_PROVIDER`(공급자의 전체 리소스 이름), `GSC_SERVICE_ACCOUNT`(서비스 계정 이메일), `AI_MONITOR_ENABLED=true`를 등록한다. 기본 속성이 위 URL이면 `GSC_PROPERTY`를 생략한다. [Secrets](https://github.com/withgoru/withgoru.github.io/settings/secrets/actions)에는 별도 보관한 강력한 암호를 `AI_REPORT_PASSPHRASE`로 등록한다. 유료 모델 변수는 비워 둬도 된다.
5. [Weekly AI visibility](https://github.com/withgoru/withgoru.github.io/actions/workflows/ai-monitor.yml)에서 `main`을 선택해 **Run workflow**를 실행한다. [암호화된 결과 복원 방법](ai-monitoring.md#결과-확인과-재실행)에 따라 `report.md`의 **Search Console 사이트맵** 표를 확인한다. 이후 목요일 11시 17분 KST에 실행하도록 예약돼 있다.

이미 `webmasters.readonly` 범위의 OAuth 액세스 토큰을 로컬 환경변수 `GSC_ACCESS_TOKEN`에 설정한 경우 아래 명령으로 사이트맵 상태만 확인할 수 있다.

```sh
python3 scripts/ai_monitor.py --gsc-sitemaps
cat measurement/ai/report.md
```

[Sitemaps.list](https://developers.google.com/webmaster-tools/v1/sitemaps/list)는 조회만 한다. [API 필드 정의](https://developers.google.com/webmaster-tools/v1/sitemaps)에 따라 `isPending`, `lastSubmitted`, `lastDownloaded`, `errors`, `warnings`를 수집한다. 처리 대기와 가져오기 실패를 구분하고 API에서 빠진 값은 `—`로 표시한다. ‘제출 목록에 없음’은 해당 속성의 API 응답에서 동일한 주소를 찾지 못했다는 뜻이다. 상태는 확인한 주차에만 기록하며 지난 주차로 소급하지 않는다.
