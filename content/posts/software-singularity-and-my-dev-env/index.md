+++
date = '2026-12-24T13:05:00+09:00'
draft = false
title = '소프트웨어 특이점 글을 읽고 돌아본, 1년 만에 바뀐 내 개발 환경'
description = 'Boris Cherny의 We are entering the software singularity를 요약하고, Agentic Engineering 이후 1년 만에 내 로컬 개발 환경에서 비운 것, 바꾼 것, 남긴 것을 정리한다.'
summary = '계획보다 구현이 빨라지는 시대에는 맥북을 깎는 일보다 저장소(repo)와 클라우드 에이전트 환경을 정리하는 일이 더 중요해진다. 다만 직접 만들고 도구를 돌리기 위한 최소한의 로컬 환경은 여전히 남는다.'
socialTitle = '1년 만에 바뀐 내 개발 환경: 비운 것, 바꾼 것, 남긴 것'
categories = ['AI', 'Engineering']
tags = ['AI', 'Agent', 'Workflow', 'DevTools', 'Herdr', 'Engineering']
ShowToc = true
TocOpen = false
+++

## Agentic Engineering 1년, 내 개발 환경에는 어떤 변화가 일어났을까? {#answer}

**Anthropic에서 Claude Code를 만든 Boris Cherny의 [We are entering the software singularity](https://borischerny.com/ai/2026/12/21/software-singularity.html)를 읽고 지난 1년을 돌아보니, 가장 큰 변화는 ‘코드를 실행하는 환경’을 로컬에서 저장소(repo)와 클라우드로 넘기기 시작했다는 점이다.** 프로젝트별 다중 버전 세팅(`pyenv`→`venv`→`uv`, `nvm`, `gvm`)처럼 맥북을 바꿀 때마다 밤을 새워 맞추던 환경은 하나씩 정리하고, Claude·Gemini·Codex 클라우드 환경에 저장소를 연결해 토큰만 허락된다면 앱으로도 일할 수 있는 구조를 만들고 있다. 반면 직접 아이디어를 만들거나 각종 도구가 의존하는 기본 `Python`·`Node`·`Go` 환경과 `zsh`(`oh-my-zsh`, `spaceship`), `neovim`·플러그인은 그대로 남겼고, 터미널은 `iTerm`에서 클라우드를 통해 접속해 `tmux`처럼 백그라운드 세션을 유지하는 [herdr](https://herdr.dev/) 워크스페이스로 옮겼다.

거대한 산업의 전환을 이야기하는 글이었는데, 읽고 나니 문득 “그럼 지난 1년 동안 내 책상 위와 맥북 안에서는 실제로 어떤 변화가 생겼지?”라는 궁금증이 들었다. 그 답을 정리해 보려 한다.

---

## 1. Boris Cherny의 글 요약: 소프트웨어 특이점의 진입

Boris Cherny(2026년 12월 21일)는 소프트웨어 프로그래밍의 역사를 **마찰(friction)**, 즉 *사람이 원하는 것과 기계가 실행하는 것 사이의 비용*이라는 관점으로 세 시대로 나눈다.

1. **기계어와 어셈블리 (1948–1957)**
2. **고급 언어 (1957–2024)**
3. **AI 프롬프팅 (2024–현재)**

고급 언어가 어셈블리에서 한 번 마찰을 크게 줄였듯, LLM과 에이전트는 또 한 번의 급격한 마찰 감소를 만들고 있다고 본다. 글에서 제시하는 주요 관찰과 수치는 다음과 같다.

- **자율 작업 시간의 급증**: 숙련된 개발자가 직접 할 때 걸리는 시간 기준으로, 모델이 혼자 끝낼 수 있는 작업 길이가 2025년 3월 약 50분에서 현재는 약 30~40시간(실무에서는 종종 그 이상) 수준으로 늘어났다고 전한다.
- **코드 작성 비중의 역전**: Claude Code가 출시된 2025년 2월에는 Anthropic에 병합되는 코드 중 Claude 작성 비중이 한 자릿수 초반이었지만, 15개월 뒤 80%를 넘었고 현재는 거의 100%에 가깝다고 밝힌다. Boris 본인도 1년 넘게 직접 손으로 코드를 한 줄도 쓰지 않았다고 적는다. 구글에서도 AI가 작성하는 신규 코드 비중이 약 1년 반 만에 3배 증가해 4분의 3 수준이 됐다고 인용한다.
- **1인 생산성과 품질 변화**: 모델 연구가 아니라 제품 개발 속도 기준으로, Anthropic 제품 엔지니어 1명의 산출물이 몇 년 전 10~100명 수준에 가까워졌고 배포 결함은 오히려 줄었다고 밝힌다. 물론 3월에 배포되어 2주간 Claude를 건망증 상태로 만든 버그가 모든 인간·자동 검사를 통과한 실패 사례도 있었다. 사후에 전체 코드를 놓고 리뷰를 재현했을 때 Opus 4.6은 여전히 놓쳤지만, 10주 뒤 출시된 Opus 4.7이 잡아냈고, 이런 실패마다 테스트 케이스로 남겨 자동화하는 식으로 시스템을 보강해 왔다고 설명한다.
- **로드맵의 축소와 역할 이동**: Claude Code 팀이 6개월 분량으로 짠 로드맵을 끝내는 데 걸린 기간이 4~6개월 → 2~3개월 → 1개월로 줄어들었고, 결국 장기 로드맵을 포기한 채 반복·탐색 프로세스 개선에 집중하게 됐다고 한다. 이제 개발의 대부분은 코딩이 아니라 **무엇을 만들지(제품 문제, 상위 시스템 설계, 가정 검증 방식)를 명확히 언어화하는 일**이 되었다.
- **여전한 병목**: 비개발 조직과의 조율, 여러 팀 간 합의, 회사 내부 프로세스, 그리고 모델이 일관된 시스템과 쓸 만한 제품을 만들도록 조종하는 일에는 여전히 상당한 인간의 노력이 필요하다.

Boris가 정의하는 **소프트웨어 특이점(software singularity)** 은 우리보다 똑똑한 기계가 등장하는 시점이 아니다. **소프트웨어를 계획하는 속도보다 만드는 속도가 더 빨라지는 지점**이다.

---

## 2. 그럼 나에게는 어떤 변화가 일어났는가?

계획과 검증이 병목이 되고 있다는 진단에 지난 1년을 대입해 보니, Anthropic 내부만큼 극단적이지는 않아도 방향은 닮아 있었다. 로컬 런타임 세팅에 들이던 시간이 자연스럽게 **저장소 컨텍스트와 에이전트 관제**로 옮겨갔다.

### 1년 전: 로컬에 모든 것이 몰린 구조

```mermaid
flowchart LR
    subgraph Local["💻 로컬 (MacBook)"]
        direction TB
        B1["<b>iTerm</b><br/>zsh · oh-my-zsh · spaceship<br/>neovim + plugins"]
        B2["<b>무거운 런타임 · 버전 관리</b><br/>pyenv → venv → uv · nvm · gvm<br/>프로젝트별 충돌 · 밤샘 트러블슈팅"]
        B1 --> B2
    end

    subgraph Cloud["☁️ 클라우드"]
        B3["<b>GitHub</b><br/>단순 코드 백업"]
    end

    B2 -->|"push / pull"| B3

    style Local fill:#f8fafc,stroke:#64748b,stroke-width:2px,color:#0f172a
    style Cloud fill:#eff6ff,stroke:#60a5fa,stroke-width:2px,stroke-dasharray:5 5,color:#1e3a8a
    style B2 fill:#fef2f2,stroke:#dc2626,color:#7f1d1d
```

### 지금: 로컬(최소 도구)과 클라우드(관제·실행) 분리

```mermaid
flowchart LR
    subgraph Local["💻 로컬 (내 기기)"]
        direction TB
        A1["<b>MacBook</b><br/>zsh · oh-my-zsh · spaceship<br/>neovim + plugins<br/>기본 Python · Node · Go"]
        A2["<b>웹 · 모바일 앱</b><br/>이동 중 지시 · PR 리뷰"]
    end

    subgraph Cloud["☁️ 클라우드 (어디서든 접근)"]
        direction TB
        A5["<b>herdr 원격 세션</b><br/>백그라운드 세션 · 에이전트 관제"]
        A4["<b>클라우드 에이전트</b><br/>Claude · Gemini · Codex"]
        A3["<b>GitHub Repo (단일 기준)</b><br/>코드 · AGENTS.md · 테스트 · CI"]
        A5 <--> A3
        A4 <--> A3
    end

    A1 <--> A5
    A2 <--> A4

    style Local fill:#f8fafc,stroke:#64748b,stroke-width:2px,color:#0f172a
    style Cloud fill:#eff6ff,stroke:#2563eb,stroke-width:2px,stroke-dasharray:5 5,color:#1e3a8a
    style A5 fill:#e0e7ff,stroke:#4f46e5,color:#1e1b4b
    style A3 fill:#dcfce7,stroke:#16a34a,color:#14532d
    style A4 fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

| 구분 | 1년 전 | 지금 |
| :--- | :--- | :--- |
| **로컬 런타임·버전 관리** | `pyenv` → `venv` → `uv`, `nvm`, `gvm` 등 다중 버전 세팅과 밤샘 트러블슈팅 | 불필요한 도구와 중복 설정을 하나씩 정리 중 |
| **작업 실행 공간** | 내 맥북 로컬 머신이 곧 개발 환경 | Claude · Gemini · Codex 클라우드 환경에 GitHub repo를 연결해 앱으로도 작업 |
| **터미널·워크스페이스** | `iTerm` 중심의 로컬 작업 | 클라우드로 접속해 `tmux`처럼 백그라운드 세션을 유지하는 [herdr](https://herdr.dev/) 원격 워크스페이스로 전환 |
| **기본 언어 환경** | 프로젝트별 복잡한 버전 관리까지 로컬에서 떠안음 | 직접 구현·도구 의존성을 위한 기본 `Python` · `Node` · `Go`만 유지 |
| **손에 익은 인터페이스** | `zsh` + `oh-my-zsh` + `spaceship`, `neovim` + 플러그인 | 그대로 유지 |

### 2.1 비우는 것: 밤새우던 버전 관리 세팅

예전에는 맥북을 새로 바꾸면 그날 밤을 통째로 태울 각오부터 했다. `pyenv`를 깔고 `venv`를 거쳐 `uv`로 넘어가고, `nvm`과 `gvm` 설정을 잡고, 경로와 권한 문제를 하나씩 풀어야 비로소 “이제 일할 수 있겠다” 싶었다.

그런데 Agentic Engineering을 본격적으로 시작하면서부터는 **있던 도구도 하나씩 정리하고 있다.** “내 맥북에서 모든 프로젝트가 완벽하게 돌아가야 한다”는 집착을 내려놓고, `AGENTS.md`, 의존성·환경 설정, 테스트·CI 검증 스크립트처럼 실행과 검증에 필요한 맥락을 가능하면 저장소(repo) 안에 남기려 한다.

### 2.2 옮기는 것: 클라우드 에이전트와 `herdr`

지금은 **토큰과 쿼터가 허락하는 한 어디서든 일하기 위해** Claude, Gemini, Codex가 제공하는 클라우드 환경에 GitHub 저장소를 연결해 두고 있다. 노트북을 펼치지 않아도 웹이나 모바일 앱으로 이슈를 확인하고 비동기 작업을 이어갈 수 있는 환경을 만드는 중이다.

하나의 도구에만 묶이지 않고 세 곳을 함께 연결해 두면 모델별 강점을 나눠 쓰기도 좋고, 한쪽 토큰이나 쿼터가 막혔을 때 다른 환경에서 이어받기도 수월하다. 결국 저장소 안의 문서, 테스트, 워크플로우가 특정 도구에 종속되지 않아야 한다는 감각도 자연스럽게 생겼다.

터미널 역시 클라우드 쪽으로 무게중심이 옮겨갔다. 예전 `iTerm`에서 직접 코드를 치던 창은 이제 **클라우드를 통해 접속하는 [herdr](https://herdr.dev/) 워크스페이스** 로 바꿨다. 자체 백그라운드 서버로 세션을 유지하면서 여러 에이전트의 상태를 살피고 병렬로 오가는 관제탑에 가깝다.

물론 클라우드 에이전트가 만능은 아니다. 토큰·쿼터 관리가 새로운 비용이 되고, 오프라인 작업이나 민감한 저장소, 빠른 로컬 디버깅처럼 여전히 내 맥북이 편한 영역도 분명히 남아 있다.

### 2.3 남기는 것: `zsh`, `neovim`, 그리고 기본 `Python`·`Node`·`Go`

그렇다고 로컬 환경을 전부 밀어버린 것은 아니다. **‘비운다’는 말은 ‘무엇을 남길지 분명해졌다’는 말에 더 가깝다.**

- **인터페이스**: 여전히 `zsh`를 쓰기 때문에 `oh-my-zsh`, `spaceship` 테마, 그리고 `neovim`과 플러그인은 계속 쓰고 있다. 에이전트가 코드를 생성하더라도 결국 로그를 훑고, 문서를 확인하고, 직접 손댈 때 가장 손에 익은 도구는 바꾸지 않게 된다.
- **기본 런타임**: `Python`, `Node`, `Go` 환경도 그대로 유지할 생각이다. 아직 떠오르는 기능을 직접 빠르게 만들어 보는 경우가 있고, 일상적으로 쓰는 각종 CLI와 개발 도구가 여전히 이 의존성들을 요구하기 때문이다.

1년 전과 다른 점은 단 하나다. *모든 프로젝트의 복잡한 실행 환경을 로컬에 껴안고 씨름하지 않는다*는 것이다.

---

## 3. 환경을 가볍게 만들수록 더 중요해지는 것

로컬 환경을 내려놓고 클라우드 에이전트와 앱으로 일하기 시작하면, 오히려 기본기가 더 또렷하게 드러난다.

1. **버전 관리와 PR 흐름**: 직접 터미널을 치는 시간이 줄어도, 결국 에이전트의 결과물을 격리하고 되돌릴 수 있는 안전망은 Git과 Pull Request다. ({{< post-link "git-in-the-ai-era" "AI 시대에도 Git을 알아야 하는 이유" >}})
2. **명세와 자동 검증**: 앱에서 편하게 작업을 지시하려면, 저장소 안에 무엇을 만들고 어떻게 통과를 판단할지 기준이 먼저 있어야 한다. ({{< post-link "tdd-sdd-pdd-agentic-engineering" "2026년 개발방법론: TDD·SDD·PDD 비교" >}})
3. **읽고 책임지는 태도**: 어디서든 쉽게 결과물을 만들 수 있게 된 만큼, “돌아가길래 일단 올렸다”가 아니라 실제로 이해하고 검증할 기준을 지키는 일이 더 중요해진다. ({{< post-link "no-ai-slop-manifesto" "No AI Slop 선언문 정리" >}})

---

## 마무리: 다음 맥북을 산다면

Boris Cherny의 말처럼 계획보다 구현이 빨라지는 시대에 들어서면서, 내게 남은 병목도 더 이상 `pyenv`나 `nvm`의 충돌이 아니게 되었다. **무엇을 만들지, 어떤 기준으로 검증할지, 그리고 그 결과를 어디까지 책임질지**를 정하는 일이 훨씬 더 큰 비중을 차지한다.

다음에 새 맥북을 받는다면 아마 밤을 새워 환경을 세팅하지는 않을 것이다. `zsh`와 `oh-my-zsh`, `spaceship`, `neovim`, 그리고 최소한의 `Python`·`Node`·`Go`만 올려두고, 클라우드 `herdr` 세션과 에이전트에 바로 접속해 다음 아이디어를 꺼내 들고 있을 것 같다.

---

## 참고 자료

- [We are entering the software singularity — Boris Cherny's Blog (2026-12-21)](https://borischerny.com/ai/2026/12/21/software-singularity.html)
- [Herdr 공식 사이트](https://herdr.dev/)
