+++
date = '2026-12-15T09:00:00+09:00'
lastmod = '2026-12-16T15:17:47+09:00'
draft = false
title = 'AI 시대의 언어 선택 #1: 왜 Go와 Rust가 주목받는가'
description = '같은 외부 API 호출을 Go와 Rust로 구현해 요청 취소, 오류 처리, 메모리 관리가 코드 리뷰와 테스트에 어떤 차이를 만드는지 살펴본다.'
summary = '여러 API 요청을 조율할 때는 Go의 취소 전파를, 메모리 제약이 큰 처리 계층에서는 Rust의 소유권 검사를 살펴보자. 두 언어로 같은 타임아웃 조건을 비교한다.'
series = 'go-and-rust'
seriesOrder = 1
seriesQuestion = 'AI 코딩 시대에 언어 선택 기준은 어떻게 달라질까?'
tags = ['AI', 'Go', 'Rust', 'Engineering', 'Agent', 'Architecture']
categories = ['AI', 'Engineering']
ShowToc = true
TocOpen = false
+++

## AI 코딩에 Go와 Rust 중 어떤 언어를 선택할까? {#answer}

**여러 API 호출과 취소를 조율한다면 Go를, 메모리와 지연 시간에 민감한 모듈에는 Rust를 먼저 검토한다.** 외부 모델의 응답을 기다리는 시간이 대부분이라면 언어를 바꿔도 대기 시간은 거의 줄지 않는다.

예를 들어 문서 검색 서비스에서 사용자가 검색을 취소하면 진행 중인 요청도 멈춰야 한다. Go에서는 [`context`의 취소 신호](https://pkg.go.dev/context)를 각 요청에 전달할 수 있다. 반면 큰 문서를 여러 함수가 나눠 처리할 때는 누가 버퍼를 소유하고 언제까지 참조할 수 있는지가 중요하다. Rust는 [소유권 규칙](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html)을 컴파일 단계에서 검사한다.

이 글에서는 AI가 만든 코드를 검토할 때 **컴파일러가 잡는 오류와 테스트로 확인할 동작**을 나누어 두 언어를 비교한다.

## 1. 병목의 이동: “작성 속도”에서 “검증 가능성”으로

에이전트에게 “외부 도구 호출을 2초 안에 끝내라”고 요청해 보자. 응답 헤더가 1초 만에 도착하고 본문을 읽는 데 4초가 걸린다면 이 코드는 요구사항을 지켰을까? 네트워크 호출이 성공했다는 사실만 검사하는 테스트는 이 문제를 놓친다.

[Anthropic의 에이전트 설계 사례](https://www.anthropic.com/research/building-effective-agents)는 실행 결과를 다음 판단의 근거로 쓰는 과정을 설명한다. 코드 작성에 적용하면 컴파일 오류, 실패한 테스트, 측정한 응답 시간이 다음 수정의 단서가 된다. 개발자가 먼저 정할 일은 어떤 결과를 성공으로 볼지다.

{{< figure src="ai-agent-language-verification-loop.svg" alt="AI 에이전트 코딩 시대의 컴파일러·린터·테스트 기반 자동 검증 루프와 Python·TypeScript, Go, Rust 역할 분담 계층도" caption="에이전트 코딩의 자동 검증 루프(상단)와 2026년 AI 시스템의 3계층 폴리글랏 역할 지도(하단)" width="820" height="560" >}}

---

## 2. AI 시대가 프로그래밍 언어에 요구하는 5가지 조건

에이전트와 인간이 협업하는 실무 코드베이스를 기준으로 보면, 오늘날 언어 선택에는 다음 다섯 가지 기술적 조건이 중요해졌다.

### ① 기계 검증 가능한 컴파일 타임 피드백 루프
동적 타입 언어에서는 함수 인자 하나를 잘못 넘겨도 실제 실행 경로가 그 줄을 밟기 전까지 오류가 드러나지 않는다. 반면 정적 타입 언어와 엄격한 컴파일러는 에이전트가 코드의 절반만 작성해도 **AST·타입 체커·차용 검사기(Borrow Checker) 수준에서 즉시 실패 이유와 정확한 라인 번호를 반환**한다. 이 에러 메시지가 곧 에이전트의 다음 수정 프롬프트가 된다.

### ② 지역 추론성(Local Reasoning)과 낮은 암묵성
LLM의 컨텍스트 윈도우는 유한하며, 불필요한 파일이 수십 개씩 끌려 들어올수록 주의력이 흐트러지는 `Context Rot` 위험이 커진다. 메타프로그래밍, 전역 몽키패칭(Monkey-patching), 깊은 상속 계층, 데코레이터 마법이 많은 언어는 **함수 하나를 이해하기 위해 프로젝트 전체를 뒤져야 한다**. 반대로 동작이 호출 지점 근처에 명시적으로 드러나는 언어일수록 모델과 인간 모두 적은 토큰으로 정확하게 코드를 읽고 고칠 수 있다.

### ③ 단일 표준 툴체인과 결정론적 포맷팅
포맷터(`Prettier` vs `Biome`), 패키지 매니저(`pip` vs `poetry` vs `uv`), 테스트 러너, 린터 설정이 프로젝트마다 제각각이면 에이전트는 매 저장소마다 환경 설정을 추측하다 토큰을 낭비한다. 언어 차원에서 **포맷·빌드·정적 분석·테스트·벤치마크 명령이 단일 표준으로 고정되어 있을수록** 에이전트가 검증 파이프라인을 자율적으로 돌리기 쉽다.

### ④ AI 워크로드 실행 효율 (동시성 I/O vs 저지연 연산)
AI 애플리케이션의 백엔드는 두 가지 극단적 워크로드를 마주한다.
- 하나는 수십 개의 LLM API 스트림·MCP 도구·DB 쿼리를 동시에 묶어 타임아웃과 취소를 제어해야 하는 **대규모 비동기 I/O 오케스트레이션**이다.
- 다른 하나는 토크나이징, 벡터 거리 계산, 임베딩 전처리, 로컬 모델 추론, 에이전트 코드 샌드박싱처럼 **밀리초(ms) 단위 지연과 메모리 점유율이 비용으로 직결되는 연산 코어**다.

### ⑤ 의존성 없는 단일 바이너리 배포와 보안 경계
에이전트에게 CLI 도구나 로컬 MCP(Model Context Protocol) 서버를 쥐여 주거나 격리 컨테이너에 띄울 때, 거대한 런타임 이미지와 가상환경 충돌은 운영 악몽이 된다. 수 MB~수십 MB짜리 **정적 링크 단일 바이너리**로 컴파일되는 언어는 cold start, 컨테이너 공격 표면(Attack Surface), 크로스 플랫폼 CLI 배포에서 압도적인 우위를 갖는다.

---

## 3. 같은 시대의 두 해법: Go vs Rust

두 예제의 성공 조건은 같다. **요청을 보내고 응답 본문까지 읽는 데 2초의 제한을 두고, HTTP 상태가 2xx일 때만 내용을 반환한다.** 두 코드 모두 호출부와 가져오기 구문을 생략한 예시다.

Go에서는 [`http.NewRequestWithContext`](https://pkg.go.dev/net/http#NewRequestWithContext)에 전달한 컨텍스트가 연결부터 응답 본문을 읽는 과정까지 적용된다. 상위 작업이 먼저 취소되면 이 요청도 더 일찍 끝날 수 있다.

```go
// Go: 호출 지점에 타임아웃과 에러 경로가 평면적으로 드러난다
func fetchTool(ctx context.Context, url string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(ctx, 2*time.Second)
	defer cancel()

	req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
	if err != nil {
		return nil, fmt.Errorf("build request: %w", err)
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return nil, fmt.Errorf("execute request: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return nil, fmt.Errorf("unexpected status: %d", resp.StatusCode)
	}
	return io.ReadAll(resp.Body)
}
```

Rust에서는 [`reqwest::RequestBuilder::timeout`](https://docs.rs/reqwest/latest/reqwest/struct.RequestBuilder.html#method.timeout)으로 요청 전체에 제한을 건다. `send()`만 시간 제한으로 감싸면 응답 헤더가 도착한 뒤 이어지는 `bytes().await`가 범위 밖에 남는다.

```rust
#[derive(Debug)]
enum ToolError {
    Timeout,
    HttpStatus(u16),
    Transport(reqwest::Error),
}

fn classify(err: reqwest::Error) -> ToolError {
    if err.is_timeout() {
        ToolError::Timeout
    } else {
        ToolError::Transport(err)
    }
}

async fn fetch_tool(client: &reqwest::Client, url: &str) -> Result<bytes::Bytes, ToolError> {
    let resp = client.get(url)
        .timeout(std::time::Duration::from_secs(2))
        .send()
        .await
        .map_err(classify)?;

    if !resp.status().is_success() {
        return Err(ToolError::HttpStatus(resp.status().as_u16()));
    }
    resp.bytes().await.map_err(classify)
}
```

**어떻게 검증할까?** 테스트 서버가 `200 OK` 헤더를 바로 보내고 본문은 4초 뒤에 보내도록 설정한다. 두 구현 모두 본문을 끝까지 기다리지 않고 시간 초과를 반환해야 한다. 이어서 본문이 즉시 오는 `201 Created`와 `503 Service Unavailable`을 각각 보내면 성공 범위와 오류 처리를 따로 검증할 수 있다.

Rust의 `Result`도 오류를 어떻게 처리할지까지 결정해 주지는 않는다. [Rust 공식 문서의 오류 처리 예제](https://doc.rust-lang.org/book/ch09-02-recoverable-errors-with-result.html)처럼 `Err`에 `unwrap()`을 호출하면 프로그램이 패닉에 빠질 수 있다. 컴파일에 성공한 뒤에도 실패 경로를 테스트해야 하는 이유다.

| 비교 축 | Go (Golang 1.26 기준) | Rust (2024 Edition · 1.90+ 기준) |
| :--- | :--- | :--- |
| **코드 검토** | 에러 반환값과 취소 신호 전파를 확인한다. | 소유권 이동과 `Result` 처리 경로를 확인한다. |
| **자동 검증** | `go test ./...`와 `go vet ./...` | `cargo test`와 `cargo clippy` |
| **수정 후 대기 시간** | 자주 바뀌는 패키지의 빌드·테스트 시간을 잰다. | 증분 빌드와 전체 빌드 시간을 나누어 잰다. |
| **오류와 값의 부재** | `(T, error)` 반환값과 `nil`을 호출자가 확인한다. | `Result`와 `Option`으로 가능한 상태를 표현한다. |
| **메모리 관리** | [Go 1.26부터 기본으로 쓰는 Green Tea GC](https://go.dev/doc/go1.26)의 영향을 실제 부하에서 측정한다. | 소유권과 `Drop`을 활용한다. 버퍼 복사와 할당 비용을 확인한다. |
| **동시성 모델** | M:N **Goroutine + Channel** (`netpoller` 내장) | `async`/`await` (Tokio 등) + `Send`/`Sync` 스레드 안전 검증 |
| **대표 AI·인프라 활용처** | 에이전트 오케스트레이터, MCP 서버, API 게이트웨이, CLI | 추론 엔진, 토크나이저, 벡터 DB, Python/JS 가속 코어, Wasm 샌드박스 |
| **주요 트레이드오프** | Sum Type 부재, 초저지연 시스템 코어에는 GC 제약 | 높은 초기 설계 복잡도, 프로토타이핑 변경 비용 |

---

## 4. 대체가 아닌 역할 재편: 2026년 폴리글랏 AI 스택

한 서비스에서 여러 언어를 쓰는 방법도 있다. 다음은 각 계층을 독립적으로 배포하고 유지할 수 있는 팀을 가정한 구성 예시다.

1. **실험·모델링·웹 UI 계층 (`Python` · `TypeScript`)**: 모델 파인튜닝, 노트북 기반 실험, 데이터 분석, 브라우저 인터랙티브 UI는 여전히 Python과 TypeScript의 생태계 생산성을 대체하기 어렵다.
2. **오케스트레이션·서비스 계층 (`Go`)**: 다중 LLM 라우팅, 도구 실행 루프, MCP 서버, 백엔드 게이트웨이, 사내 CLI 배포처럼 **동시성 I/O와 운영 단순성이 핵심인 구간**에서 Go가 빛난다.
3. **고성능 코어·툴체인·보안 계층 (`Rust`)**: `uv`, `ruff`, `pydantic-core`, `Polars`, Hugging Face `tokenizers`, `tiktoken`, `Qdrant`, `Candle`, Wasm 샌드박스처럼 **Python/JS가 병목을 느끼는 바닥 계층**을 Rust가 교체한다.

> **도입 전 확인할 점**
>
> 같은 입력으로 기존 서비스와 후보 구현의 처리량, 상위 1% 요청의 지연 시간, 최대 메모리 사용량을 비교한다. 성능 차이가 작다면 기존 언어를 유지하는 쪽이 빌드와 배포를 단순하게 만든다.

---

## 마치며

이번 **1부(`#1`)** 에서는 AI 에이전트 시대에 코드의 무게중심이 “생성”에서 **“검증과 운영”** 으로 이동한 배경, 언어에 요구되는 5대 조건, 그리고 Go와 Rust가 각각 다른 철학으로 그 요구에 답하는 구조를 정리했다.

- **{{< post-link "ai-era-go-and-rust-part2" "2부(#2)" >}}** 에서는 **Go** 를 깊게 파고든다. GMP 스케줄러, `context` 취소 전파, **Go 1.25의 `testing/synctest`** 와 **Go 1.26의 기본 Green Tea GC**, 실전 에이전트 Fan-out 패턴과 AI가 Go 코드를 짤 때 자주 빠지는 함정을 코드와 함께 해부한다.
- **{{< post-link "ai-era-go-and-rust-part3" "3부(#3)" >}}** 에서는 **Rust** 를 다룬다. 차용 검사기가 찾아내는 참조 오류, **Rust 2024 Edition(`async |x|`)과 1.90 LLD 링커**, Python·JS·AI 바닥을 다시 쓰는 Rust 코어 사례, 그리고 Go vs Rust 실전 선택 체크리스트로 시리즈를 완결한다.

---

## 참고 자료

- [The Go Programming Language Official Documentation](https://go.dev/doc/)
- [The Rust Programming Language Official Site](https://www.rust-lang.org/)
- [Anthropic - Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [Andrej Karpathy - Software in the Era of AI](https://www.youtube.com/watch?v=LCEmiRjPEtQ)
