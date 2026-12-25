+++
date = '2026-12-25T17:20:00+09:00'
draft = false
title = '클라우드 에이전트에 GitHub Repo를 연결하기 전, 꼭 확인하는 보안·권한 체크리스트'
description = 'Claude·Gemini·Codex 같은 클라우드 코딩 에이전트에 GitHub 저장소를 연결하기 전, 최소 권한·.gitignore·시크릿 보호·브랜치 보호·읽기 전용 advisor 분리까지 점검할 보안 체크리스트를 정리한다.'
summary = '클라우드 에이전트를 편하게 쓰려면 최소 권한과 격리, .gitignore 및 시크릿 차단, main 보호와 Actions 최소 권한, 읽기 전용 검토 에이전트(advisor) 교차 검토를 연결 전에 먼저 잠가 두어야 한다.'
socialTitle = '클라우드 에이전트 GitHub 연결 전: 보안·권한 체크리스트'
categories = ['AI', 'Engineering']
tags = ['AI', 'Agent', 'Security', 'GitHub', 'Workflow', 'DevTools']
ShowToc = true
TocOpen = false
+++

## 클라우드 코딩 에이전트에 GitHub 저장소를 연결할 때 가장 먼저 막아야 할 위험은 무엇일까? {#answer}

**편의성보다 ‘최소 권한’과 ‘격리’를 먼저 잠그고 연결해야 한다.** 클라우드 에이전트는 단순 코드 백업 도구가 아니라 코드를 읽고, 명령을 실행하고, 브랜치와 PR을 만드는 능동적 주체다. 연결 전에 저장소 접근 범위 제한, `.gitignore` 및 시크릿 노출 차단, `main` 직접 반영 금지(브랜치 보호·Rulesets·Actions 최소 권한·CI 통과 필수), 그리고 구현 에이전트와 읽기 전용 검토 에이전트(`advisor`)의 역할 분리를 먼저 갖춰야 한다. 고객 데이터·결제·운영 인프라처럼 사고 비용이 큰 저장소는 클라우드 연결 예외로 두고 로컬에서 다루는 편이 안전하다.

앞선 글({{< post-link "software-singularity-and-my-dev-env" "소프트웨어 특이점 글을 읽고 돌아본, 1년 만에 바뀐 내 개발 환경" >}})에서 로컬 환경을 가볍게 비우고 Claude·Gemini·Codex 같은 클라우드 환경에 GitHub 저장소를 연결하기 시작했다고 정리했다. 막상 여러 저장소를 연결해 보니 가장 먼저 걸리는 문제는 속도가 아니라 **권한과 사고 방지선**이었다.

---

## 1. 왜 클라우드 에이전트 연결은 일반 GitHub 연동과 다른가?

일반적인 GitHub 연동(문서 뷰어, 단순 백업, 정적 배포)은 대부분 정해진 파일을 읽거나 빌드 결과만 올린다. 반면 클라우드 코딩 에이전트는 샌드박스 안에서 저장소를 클론하고, 패키지를 설치하고, 테스트와 스크립트를 실행하며, 새 브랜치를 만들어 Pull Request(PR)를 연다.

```mermaid
flowchart LR
    A["<b>1. 저장소 접근</b><br/>All repos vs 선택 저장소<br/>읽기 · 쓰기 권한 범위"] --> B["<b>2. 시크릿 · 파일 노출</b><br/>.env · 인증서 · 키<br/>.gitignore 누락 · 과거 커밋"]
    B --> C["<b>3. 샌드박스 실행</b><br/>외부 네트워크 · 패키지 설치<br/>간접 프롬프트 인젝션"]
    C --> D["<b>4. 브랜치 · PR 반영</b><br/>main 직접 push 여부<br/>CI · Actions · advisor"]

    style A fill:#f8fafc,stroke:#64748b,stroke-width:2px,color:#0f172a
    style B fill:#fef2f2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d
    style C fill:#fffbeb,stroke:#d97706,stroke-width:2px,color:#78350f
    style D fill:#eff6ff,stroke:#2563eb,stroke-width:2px,color:#1e3a8a
```

어느 한 단계라도 넓게 열려 있으면 실수나 오판 한 번이 그대로 저장소 전체의 사고로 번진다. 그래서 “문제가 생기면 고치지”가 아니라 **연결하기 전에 미리 막아 두는 순서**가 필요하다.

---

## 2. 연결 전: 저장소와 계정 권한부터 좁히기

가장 효과적인 방어는 접근 범위 자체를 줄이는 것이다.

- **선택한 저장소만 허용**: GitHub App이나 연동을 설치할 때 `All repositories` 대신 **Only select repositories** 를 선택한다. 새 저장소를 만들었을 때도 자동으로 열리지 않는다.
- **PAT를 쓸 때는 Fine-grained PAT 사용**: 개인 액세스 토큰이 필요하다면 범위가 넓은 Classic PAT 대신 **Fine-grained personal access token** 으로 저장소를 지정하고 만료 기한과 최소 권한만 부여한다.
- **위험도가 낮은 저장소부터 시작**: 처음에는 개인용 프로젝트, 실험용 저장소, 공개 블로그처럼 되돌리기 쉬운 저장소만 연결한다. 고객 데이터, 결제 로직, 운영 인프라, 사내 비공개 저장소는 기본 제외 대상으로 둔다.
- **읽기·쓰기 권한 분리**: 코드 분석·리뷰·문서 점검만 맡길 연동에는 읽기 권한만 주고, 구현을 맡길 연동도 브랜치 생성과 PR 작성까지만 허용한다.
- **미사용 연동 정리**: 테스트 삼아 연결한 앱이나 오래 쓰지 않는 저장소 권한은 정기적으로 회수한다.

---

## 3. `.gitignore`와 시크릿 관리: 에이전트에게 진짜 키를 주지 않는 법

클라우드 에이전트 환경에서 가장 흔한 사고는 **개발자도 잊고 있던 민감 파일이 그대로 저장소나 PR에 딸려 올라가는 일**이다.

### 3.1 `.gitignore`로 민감 파일과 임시 산출물 차단

사람이 직접 커밋할 때는 눈으로 걸러내던 파일도, 에이전트가 `git add` 와 커밋을 자동화하면 의도치 않게 포함될 수 있다. 저장소를 연결하기 전에 루트 `.gitignore`([GitHub 공식 문서](https://docs.github.com/ko/get-started/git-basics/ignoring-files))에 최소한 다음 패턴은 넣어 두는 편이 좋다.

```gitignore
# 환경 변수 및 시크릿 (예시 파일만 추적 허용)
.env
.env.*
!.env.example
.envrc

# 인증서 · 개인 키 · 클라우드 · 인프라 상태
*.pem
*.key
*.p12
*.tfvars
credentials.json
service-account*.json

# 로컬 전용 에이전트 설정 · 임시 로그
.claude/settings.local.json
.codex/
.gemini/
*.log
tmp/
```

여기서 꼭 기억해야 할 함정이 있다. **`.gitignore`는 아직 추적(track)되지 않은 파일에만 적용된다.** 이미 한 번 커밋된 `.env` 나 키 파일은 `.gitignore`에 뒤늦게 추가해도 계속 추적된다.

- 추적만 해제할 때: `git rm --cached .env` 로 인덱스에서 빼고 커밋한다. 단, **`git rm --cached`는 최신 트리(HEAD)에서만 제거할 뿐 과거 커밋 히스토리에는 파일이 그대로 남는다.** 클라우드 에이전트는 저장소를 클론할 때 과거 히스토리까지 읽을 수 있다.
- **이미 커밋·푸시된 키라면**: 히스토리를 정리하더라도 누군가 이미 복제하거나 캐싱했을 수 있으므로, **가장 먼저 해당 키를 폐기하고 재발급(rotate)** 한 뒤 연결 전에 기존 히스토리(`git log` 또는 시크릿 스캐너)를 점검해야 한다.

### 3.2 `.env.example` 분리와 Secret Scanning

실제 운영 키 대신 `.env.example` 처럼 필요한 변수 이름만 적어 둔 예시 파일을 커밋한다. 샌드박스에서 테스트가 꼭 필요하면 **최소 권한·만료 기한이 있는 테스트 전용 키**만 별도로 발급해 넣고, 운영 키는 절대 넘기지 않는다.

여기에 더해 GitHub의 [Secret scanning](https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning)과 [Push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection)을 켜 두면, 하드코딩된 토큰이나 키가 **GitHub로 푸시(또는 웹 UI 커밋·파일 업로드·API 요청)될 때** 저장소 유입을 한 번 더 차단할 수 있다. (로컬 `git commit` 자체를 막으려면 pre-commit 훅을 따로 두어야 한다.)

설정 경로는 저장소의 `Settings → Security and quality → Advanced Security` 아래 `Secret Protection` 섹션이다. 다만 **Public 저장소는 무료**지만, **Private 저장소에서는 조직(Organization) 소유 + Team/Enterprise 및 유료 GitHub Secret Protection 라이선스**가 필요하다. 개인 계정의 비공개 저장소라면 `gitleaks` 나 `trufflehog` 같은 pre-commit 훅 또는 CI 시크릿 스캐너로 보완하는 편이 현실적이다.

---

## 4. 런타임 · 네트워크 · 프롬프트 인젝션 대비

저장소 파일과 시크릿을 정리했다면, 이제 클라우드 샌드박스 **안에서** 실행 중에 벌어질 수 있는 위험을 점검한다.

- **외부 네트워크와 패키지 설치**: 에이전트가 문제를 풀다 존재하지 않는 패키지나 잘못된 의존성을 설치하려 들 수 있다. 가능하면 샌드박스의 외부 네트워크 접근을 필요한 도메인으로 제한하고, 새 의존성이 추가된 PR은 유독 눈여겨본다.
- **간접 프롬프트 인젝션 주의**: 외부 이슈, PR 코멘트, 서드파티 README, 웹 문서 안에 에이전트의 행동을 가로채려는 지시문이 숨어 있을 수 있다. 신뢰할 수 없는 외부 텍스트를 읽은 에이전트가 파일 삭제, 시크릿 출력, 임의 URL 호출을 시도하지 않도록 권한과 승인 절차를 유지한다.
- **세션과 임시 권한 정리**: 긴 작업이 끝났으면 열려 있는 클라우드 세션이나 임시 발급한 토큰을 정리해 불필요한 접근 경로를 남기지 않는다.

---

## 5. 브랜치 보호 · Actions 최소 권한 · CI 게이트

마지막 안전망은 에이전트가 만든 변경 사항이 바로 운영 본진으로 들어오지 못하도록 GitHub 쪽에 규칙을 거는 것이다.

- **`main` 직접 push 금지**: GitHub의 [Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)(또는 Branch protection rules)에서 기본 브랜치 보호를 켜고, 모든 변경이 PR을 거치도록 강제한다. Public 저장소는 Free에서도 무료지만, **Private 저장소는 GitHub Pro 이상(조직은 Team 이상)** 부터 지원된다.
- **자동 검증(CI) 통과 필수**: 테스트, 린트, 타입 검사, 빌드 같은 상태 체크(Status checks)를 필수 조건으로 묶어 둔다. 에이전트가 “완료했습니다”라고 말하더라도 CI가 실패하면 병합되지 않게 만든다.
- **`GITHUB_TOKEN` 권한 최소화**: 클라우드 에이전트는 외부 포크가 아니라 원본 저장소의 브랜치로 직접 PR을 여는 경우가 많다. `Settings → Actions → General → Workflow permissions`에서 기본 `GITHUB_TOKEN` 권한을 **읽기 전용**으로 유지하고 `Allow GitHub Actions to create and approve pull requests`를 꺼 두며, 운영 배포용 시크릿은 `main` 브랜치와 GitHub Environments 승인 뒤에 격리한다.
- **민감 경로와 `CODEOWNERS`**: `.github/workflows/`, 인프라 코드, 인증·권한 모듈은 물론이고 에이전트의 규칙과 도구 권한을 좌우하는 **`AGENTS.md`, `CLAUDE.md`, `.claude/settings.json`, `.mcp.json`** 도 민감 경로로 취급한다. [CODEOWNERS](https://docs.github.com/ko/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) 파일만 두면 리뷰 요청만 갈 뿐 병합을 막지 못하므로, Ruleset에서 `Require review from Code Owners`를 켜고 `/.github/CODEOWNERS` 자체도 보호해야 한다. 다만 GitHub는 **PR 작성자 본인의 Approve를 허용하지 않기 때문에**, 1인 개발자가 개인 OAuth/토큰으로 에이전트 PR을 여는 구조라면 CI 민감 경로 경고와 수동 병합 원칙을 병행해야 현실적이다.

이 구조는 앞서 다룬 {{< post-link "git-in-the-ai-era" "AI 시대에도 Git을 알아야 하는 이유" >}}의 GitHub Flow 안전망과 {{< post-link "tdd-sdd-pdd-agentic-engineering" "2026년 개발방법론: TDD·SDD·PDD 비교" >}}의 자동 검증 전략이 클라우드 환경에서 그대로 맞물리는 지점이다.

---

## 6. 구현 에이전트와 `advisor`(읽기 전용 검토) 역할 분리

여러 에이전트를 함께 쓸 때 보안과 품질을 동시에 끌어올리는 실용적인 패턴은 **만드는 에이전트와 검수하는 에이전트를 나누는 것**이다.

| 역할 | 권한 범위 | 주요 책임 |
| :--- | :--- | :--- |
| **구현 에이전트 (Executor)** | 파일 수정 · 브랜치 · PR 생성 (단, `main` 직접 push 금지) | 이슈 구현, 테스트 실행, 초안 작성 |
| **검토 에이전트 (`advisor`)** | **읽기 전용** (수정 · push · merge 권한 없음) | 팩트체크, 논리 점검, `.gitignore`·시크릿·권한 변경 감사 |
| **사람 (최종 승인자)** | 병합(merge) · 배포 · 키 관리 | 검토 결과 확인, 예외 판단, 최종 승인 및 책임 |

특히 프롬프트로 “읽기만 해 달라”고 부탁하는 것과 **실제로 쓰기 권한이 없는 토큰·도구 환경으로 분리**하는 것은 방어 수준이 다르다. 가능하다면 **`advisor`를 별도 모델이나 독립된 컨텍스트로 분리**해 같은 모델이 반복하기 쉬운 사각지대를 줄이는 편이 좋다. 실제로 블로그 글을 쓰거나 코드 PR을 올릴 때도, 구현을 마친 뒤 읽기 전용 `advisor`에게 원문 대조, 과도한 권한 변경, `.gitignore` 누락, 렌더링 오류를 한 번 더 훑게 하면 사람이 모바일 앱에서 최종 확인할 때 판단 속도와 정확도가 크게 올라간다.

물론 `advisor`도 보조 필터일 뿐이다. 최종 병합 버튼과 결과에 대한 책임은 언제나 사람에게 남는다.

---

## 7. 실전 적용: 연결 전 1분 체크리스트

새 저장소를 클라우드 에이전트에 연결할 때마다 아래 표를 위에서부터 한 번씩 확인한다.

| 단계 | 점검 항목 | 확인 |
| :--- | :--- | :---: |
| **저장소 선별** | 고객 데이터 · 결제 · 운영 인프라 · 민감 비공개 저장소가 아닌가? | ☐ |
| **접근 범위** | `All repositories` 대신 `Only select repositories`(또는 Fine-grained PAT)로 제한했는가? | ☐ |
| **`.gitignore`** | `.env`, 키, 크리덴셜, 로컬 에이전트 설정, 임시 로그가 차단됐고 과거 커밋에도 없는가? | ☐ |
| **시크릿 보호** | 운영 키가 없으며, Secret scanning/Push protection(또는 `gitleaks` 등)을 확인했는가? | ☐ |
| **런타임 · Actions** | 신규 의존성·외부 네트워크를 점검하고 `GITHUB_TOKEN` 기본 권한을 읽기 전용으로 뒀는가? | ☐ |
| **브랜치 보호** | `main` 직접 push를 막고 PR과 CI 통과를 필수로 걸었는가? | ☐ |
| **민감 경로** | `.github/workflows/`, 인증·인프라, `AGENTS.md`·`CLAUDE.md`·`.mcp.json` 변경을 별도 확인하는가? | ☐ |
| **`advisor` 분리** | 읽기 전용 검토(`advisor`)로 변경 사항과 권한·시크릿 노출을 교차 점검하는가? | ☐ |

### 클라우드에 올리지 않고 로컬에 남길 저장소 기준

- 유출 시 법적·금전적 피해가 큰 고객 개인정보·결제·인증 핵심 저장소
- 사내망이나 전용 하드웨어에만 접근할 수 있는 레거시 환경
- 보안 규정상 외부 클라우드 반출이 금지된 프로젝트

---

## 마무리

보안 체크리스트는 클라우드 에이전트의 발목을 잡는 벽이 아니다. 반대로 **마음 놓고 노트북을 덮고, 모바일 앱으로 작업을 지시하고, PR을 검토할 수 있게 해 주는 안전장치**다.

{{< post-link "ai-literacy-part5" "AI 리터러시 #5: 검증 리터러시·보안과 인간의 책임" >}}에서 강조했듯, 도구가 코드를 대신 작성하고 클라우드로 옮겨 갈수록 “누구에게 어디까지 열어 둘 것인가”를 결정하고 검증하는 일은 결국 사람의 몫이다. 다음 저장소를 연결하기 전, `.gitignore` 한 줄과 권한 설정 한 번만 먼저 확인해 두자.

---

## 참고 자료

- [GitHub Docs — Ignoring files(파일 무시)](https://docs.github.com/ko/get-started/git-basics/ignoring-files)
- [GitHub Docs — Secret scanning](https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning)
- [GitHub Docs — Push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection)
- [GitHub Docs — About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)
- [GitHub Docs — 코드 소유자 정보 (CODEOWNERS)](https://docs.github.com/ko/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
