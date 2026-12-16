+++
date = '2026-12-17T09:00:00+09:00'
draft = false
title = 'AI 시대의 언어 선택 #3: Rust — 컴파일러와 코어의 힘'
description = 'Rust의 소유권·Send/Sync·대수적 타입, Rust 2024·1.90 LLD 링커, Python/JS/AI 코어 사례, AI 안티패턴과 Go vs Rust 선택 기준을 정리한다.'
series = 'go-and-rust'
seriesOrder = 3
seriesQuestion = 'Rust 컴파일러는 AI가 작성한 코드에서 어떤 오류를 잡을까?'
tags = ['AI', 'Rust', 'Systems', 'Engineering', 'Performance', 'Architecture']
categories = ['AI', 'Engineering']
ShowToc = true
TocOpen = true
+++

불과 몇 년 전만 해도 **Rust** 는 “성능과 안전성은 최고지만, 차용 검사기(Borrow Checker)와의 싸움 때문에 일반 웹·애플리케이션 팀이 도입하기에는 생산성이 떨어지는 언어”라는 인식이 강했다.

그런데 AI 코딩 시대에 접어들며 역설적인 현상이 벌어지고 있다. **Rust의 높은 진입 장벽(보일러플레이트·트레이트·라이프타임 맞추기)은 코딩 에이전트가 흡수하고, 반대로 Rust 컴파일러의 극단적인 엄격함은 AI가 짠 코드의 안전성을 수학적으로 보증하는 검증기(Verification Oracle)가 되어 주기 시작했기 때문**이다.

이번 **3부(`#3`)** 에서는 Rust의 컴파일 타임 안전망이 왜 AI 시대에 빛나는지, **Rust 2024 Edition(1.85)과 1.90** 의 개선 사항, Python·JS·AI 인프라 바닥을 바꾸고 있는 Rust 코어 사례, 그리고 Go vs Rust 최종 선택 기준을 정리한다.

---

## 1. 역설적 시너지: AI가 장벽을 낮추고, `rustc` 가 환각을 막는다

[1부(#1)](/posts/ai-era-go-and-rust-part1/) 에서 정리한 것처럼, 에이전트 코딩에서 무서운 버그는 “문법이 틀려 실행조차 안 되는 코드”가 아니라 **“정상 작동하는 것처럼 보이지만 엣지 케이스에서 메모리를 오염시키거나 Null 포인터·레이스 컨디션을 터뜨리는 코드”** 다.

Rust는 이 종류의 결함을 실행 전 컴파일 단계에서 구조적으로 차단한다.

{{< figure src="rust-ownership-and-polyglot-core.svg" alt="Rust 컴파일 타임 소유권·Send/Sync·대수적 타입 검증 안전망과 Python·TypeScript 인터페이스를 지탱하는 Rust 2계층 코어 아키텍처" caption="AI x Rust 컴파일 타임 검증 안전망(상단)과 Python·JS·AI 인프라를 떠받치는 Rust 2계층 코어 구조(하단)" width="820" height="560" >}}

### ① 소유권(Ownership)과 `Send` / `Sync`
모든 값은 단 하나의 소유자(Owner)를 가지며, 가변 참조(`&mut T`)는 동시에 단 하나만 허용된다. 더 나아가 스레드 간에 소유권을 안전하게 옮길 수 있는 타입(`Send`)과 참조를 공유할 수 있는 타입(`Sync`)을 타입 시스템 자체가 구분한다. AI가 실수로 비스레드 안전 객체를 여러 Tokio 태스크에 넘기려 하면 **테스트를 짜기도 전에 `rustc` 가 컴파일을 거부한다**.

### ② 대수적 타입(`enum` + `match`)과 `Result` / `Option`
Go와 가장 대비되는 Rust의 무기다. Rust에는 `null` 이 없으며, 가능한 상태와 에러를 `enum` 으로 정확히 모델링하면 `match` 분기 중 **단 하나만 빠져도 컴파일이 통과하지 않는다**. 에이전트에게 새 도구 상태나 오류 변형을 추가하라고 시켰을 때, 프로젝트 전체에서 수정이 누락된 모든 파일을 컴파일러가 목록으로 뽑아 준다.

---

## 2. 실전 코드: 에이전트 상태 머신과 Rust 2024 Edition

아래 코드는 AI 에이전트의 도구 실행 결과를 대수적 타입으로 봉인하고, 비동기 클로저(`async |...|`)를 활용해 재시도 가능한 실행 루프를 구성한 예시다.

```rust
use std::future::Future;

#[derive(Debug)]
pub enum ToolOutcome {
    Answered { text: String, tokens_used: u32 },
    NeedsApproval { tool_name: String, reason: String },
}

#[derive(Debug)]
pub enum AgentError {
    Timeout,
    Unauthorized(String),
    Backend(String),
}

// Rust 2024 Edition (1.85+)에서는 async 클로저와 AsyncFn trait가 표준 지원된다.
pub async fn run_with_retry<F>(
    mut attempt: impl AsyncFnMut(u8) -> Result<ToolOutcome, AgentError>,
    max_retries: u8,
) -> Result<ToolOutcome, AgentError> {
    let mut last_err = AgentError::Timeout;
    for round in 0..=max_retries {
        match attempt(round).await {
            Ok(outcome) => return Ok(outcome),
            Err(AgentError::Unauthorized(msg)) => return Err(AgentError::Unauthorized(msg)),
            Err(err @ (AgentError::Timeout | AgentError::Backend(_))) => last_err = err,
        }
    }
    Err(last_err)
}

pub fn render_status(outcome: &ToolOutcome) -> String {
    match outcome {
        ToolOutcome::Answered { text, tokens_used } => {
            format!("완료 ({tokens_used} tokens): {text}")
        }
        ToolOutcome::NeedsApproval { tool_name, reason } => {
            format!("승인 대기 [{tool_name}]: {reason}")
        }
    }
}
```

이 코드에서 두 가지 최신 Rust 엔지니어링 포인트를 주목할 필요가 있다.

1. **`AgentError::Unauthorized` 와 재시도 가능 에러의 컴파일 타임 분리**: `run_with_retry` 안에서 `Unauthorized` 는 즉시 실패로 빠지고 `Timeout`/`Backend` 만 재시도한다. 만약 팀원이 `AgentError` 에 새 항목(예: `QuotaExceeded`)을 추가하고 `match` 분기를 고치지 않으면 컴파일 자체가 실패해 실수를 원천 차단한다.
2. **Rust 2024 Edition (Rust 1.85)과 Rust 1.90의 생산성 향상**:
   - 과거 Rust에서는 비동기 콜백 함수를 제네릭으로 받으려면 `F: FnMut(u8) -> Fut` + `Fut: Future<Output = ...>` 처럼 복잡한 바운드와 라이프타임 트릭을 써야 했고, AI도 여기서 자주 막혔다. **Rust 2024 Edition(1.85)** 에서 `async |round| { ... }` 문법과 **`AsyncFn` / `AsyncFnMut` / `AsyncFnOnce`** 트레이트가 안정화되고 RPIT(`impl Trait`) 라이프타임 캡처 규칙이 정리되면서 비동기 고차 함수 작성이 훨씬 직관적으로 바뀌었다.
   - 이어 **Rust 1.90** 에서는 `x86_64-unknown-linux-gnu` 리눅스 타깃의 기본 링커가 기존 BFD(`ld`)에서 고속 **LLD 링커**로 전환되고 `cargo publish --workspace` 가 내장되어, AI 에이전트가 `cargo test` · 빌드를 반복할 때 발목을 잡던 링크 대기 시간도 눈에 띄게 줄었다.

---

## 3. Rust로 만든 대표 프로젝트 3선: 바닥 계층에서 수행한 역할

오늘날 우리가 직접 Rust 코드를 한 줄도 쓰지 않더라도, 실무에서 쓰는 AI·웹·클라우드 인프라의 핵심 엔진은 빠르게 Rust로 교체되고 있다. Python과 TypeScript가 **우아한 상단 인터페이스(API)** 를 맡고 Rust가 **PyO3·NAPI-RS·Wasm 경계 아래의 연산 코어**를 맡는 2계층 구조부터, 클라우드 격리 하이퍼바이저까지 대표 프로젝트 3가지를 통해 Rust가 어떤 결정적 역할을 수행했는지 살펴보자.

### ① `uv` (Astral) — Python 패키징·실행 툴체인의 세대 교체
Python의 패키지 설치(`pip`), 가상환경(`venv`), 의존성 잠금(`poetry`/`pip-tools`), Python 버전 관리를 하나로 통합해 기존 도구 대비 10~100배 속도로 대체하고 있는 차세대 표준 툴체인이다(같은 팀의 린터 `ruff` 와 함께 Python 개발 환경을 재편하고 있다).
- **부트스트랩 의존성 제거**: Python 환경을 설치·관리하는 도구가 정작 Python 인터프리터 위에서 돌던 모순을 깨고, 외부 런타임이 전혀 필요 없는 단일 네이티브 바이너리로 즉시 실행된다.
- **GIL 없는 병렬 처리와 Zero-copy 파싱**: `Tokio` 기반 대규모 비동기 메타데이터 조회, 멀티코어 병렬 Wheel 압축 해제, 하드링크/CoW 글로벌 캐시, PubGrub 의존성 해석 알고리즘의 CPU 집약 연산을 데이터 레이스나 GC 멈춤 없이 밀어붙인다. 수만 줄의 패키지 메타데이터도 불필요한 힙 복사 없이 슬라이스 참조(`&str`, `&[u8]`) 중심으로 처리해 PyTorch·Transformers 같은 무거운 AI 의존성 설치 시간을 분 단위에서 초 단위로 줄였다.

### ② `Qdrant` — GC 없는 초저지연 AI 벡터 데이터베이스
RAG(검색 증강 생성), 시맨틱 검색, 추천 시스템에서 수백만~수억 개의 고차원 임베딩 벡터를 밀리초 단위로 유사도 검색(ANN)하고 메타데이터 필터링까지 수행하는 AI 네이티브 벡터 데이터베이스다.
- **Zero-GC로 `p99` Tail Latency 안정화**: 수십 GB 규모의 벡터 인덱스를 메모리에 상주시킬 때 JVM이나 Go 기반 저장소에서 종종 발생하는 GC 힙 스캔 지연 스파이크가 원천적으로 없다.
- **하드웨어 밀착 최적화(SIMD & `mmap`)**: 코사인 유사도·내적 연산 같은 핵심 루프에 `AVX-512`·`NEON` SIMD 명령어를 직접 적용하고, `mmap` 기반 디스크 매핑과 스칼라/바이너리 양자화로 메모리 레이아웃을 바이트 단위로 제어한다.
- **안전한 고동시성 인덱싱**: 실시간 벡터 삽입, 세그먼트 병합, HNSW 그래프 탐색이 동시에 일어나는 멀티스레드 환경에서 소유권과 `Send`/`Sync` 규칙이 동시성 메모리 오염을 컴파일 타임에 차단한다.

### ③ `Firecracker` (AWS) — 클라우드 서버리스와 AI 에이전트 격리 마이크로VM
AWS Lambda와 Fargate의 핵심 가상화 엔진으로 개발되었으며, 오늘날 AI 코딩 에이전트가 생성한 비신뢰 코드를 안전하게 격리 실행하는 클라우드 샌드박스 인프라에서도 널리 채택되는 경량 VMM(Virtual Machine Monitor)이다.
- **하이퍼바이저 보안 경계의 메모리 안전성**: 기존 범용 가상화 도구(QEMU 등)는 거대한 C 코드베이스로 인해 Buffer Overflow나 Use-after-free 같은 메모리 취약점 공격 표면이 넓었다. Rust는 가비지 컬렉터 없이도 컴파일 타임 소유권 검증으로 메모리 안전성을 보증해 멀티테넌트 격리 경계의 신뢰성을 근본적으로 높였다.
- **극한의 저오버헤드와 밀리초 단위 부팅**: Linux KVM 위에서 필수 가상 장치(`virtio-net`, `virtio-block` 등)만 최소한으로 구현하고 Zero-cost 추상화를 적용해, 마이크로VM당 약 5MB 미만의 메모리 오버헤드와 약 125ms 수준의 빠른 부팅 시간을 달성했다. “AI가 짠 코드를 안전하고 빠르게 실행했다가 즉시 폐기하는” 에이전트 샌드박스 워크로드에 완벽히 부합한다.

### 그 외 Python · JS · AI 생태계 전반의 확산
이 세 프로젝트 외에도 Rust는 각 생태계의 병목 코어를 광범위하게 대체하고 있다.
- **Python & 데이터 코어**: `pydantic-core`(Pydantic v2 스키마 검증), `Polars`(고성능 데이터프레임), Hugging Face `tokenizers` · OpenAI `tiktoken`(BPE 토크나이징)이 PyO3 경계 아래에서 GIL 병목과 CPU 비용을 극적으로 낮췄다.
- **프론트엔드·웹 툴체인**: `SWC`, `Biome`, `Turbopack`, `Oxc`, `Rolldown` 이 JavaScript 기반 파서·린터·번들러를 대체하며 에이전트 코딩의 로컬 검증 속도를 끌어올렸다.
- **AI 추론 엔진 & Wasm 격리**: `Candle`(Hugging Face Rust ML 프레임워크), `LanceDB`, 그리고 WebAssembly(`WASI`) 기반 에이전트 플러그인 샌드박스인 `Wasmtime` 등이 예측 가능한 저지연 AI 코어를 담당한다.

---

## 4. Rust의 한계와 AI 코딩 시 주의할 4대 안티패턴

Rust 컴파일러가 아무리 강력해도 **"컴파일을 통과했다 = 설계가 올바르다"** 는 뜻은 아니다. 특히 코딩 에이전트는 컴파일 에러를 빨리 없애려는 보상 편향 때문에 오히려 안전망을 우회하는 안티패턴을 만들기 쉽다.

1. **`.clone()` 도배로 Borrow Checker 회피**: 참조와 수명 설계를 고민하는 대신 대용량 문자열·벡터마다 `.clone()` 을 붙여 소유권 오류를 덮어 버린다. 컴파일은 통과하지만 Zero-cost 추상화의 이점을 잃고 메모리 복사가 폭증한다.
2. **`.unwrap()` / `.expect()` 패닉 폭탄**: `Result` 나 `Option` 을 호출부로 전파(`?`)하거나 적절히 복구하는 대신 `.unwrap()` 으로 끝내면, 프로덕션 엣지 케이스에서 서버 전체 패닉(Panic)으로 이어진다.
3. **`Arc<Mutex<T>>` 남발과 비동기 데드락**: 공유 상태 구조를 단순화하는 대신 모든 필드를 `Arc<Mutex<...>>` 로 감싸고, `.await` 경계를 넘겨 락(`MutexGuard`)을 쥔 채 대기해 데드락을 유발한다.
4. **불필요한 `unsafe` 블록 탈출구**: 타입 시스템이 막는 구현을 AI가 `unsafe` 블록으로 강행해 메모리 안전성 증명 자체를 무력화하는 경우다.

> **개발자 참고 (AI가 안전망을 우회하지 못하게 막는 Cargo / Clippy 린트)**
> Rust 프로젝트의 루트(`lib.rs`/`main.rs`)나 `Cargo.toml` `[lints.clippy]` 에 아래 규칙을 걸어 두면 에이전트의 꼼수를 컴파일·린트 단계에서 원천 차단할 수 있다.
> - `#![forbid(unsafe_code)]` (외부 FFI가 없는 일반 서비스 크레이트에서 `unsafe` 전면 금지)
> - `clippy::unwrap_used = "deny"`, `clippy::expect_used = "deny"` (`.unwrap()` 대신 `?` 연산자와 명시적 에러 처리 강제)
> - `clippy::await_holding_lock = "deny"` (비동기 `.await` 중 `Mutex` 락 보유 차단)

또한 컴파일 속도 자체는 Go보다 느리므로, 빠른 비즈니스 실험이 매일 바뀌는 초기 SaaS 레이어까지 무조건 Rust로 짜는 것은 과설계(Over-engineering) 위험이 크다는 점도 분명히 인지해야 한다.

---

## 5. 시리즈 완결: 내 프로젝트에 Go vs Rust 선택 체크리스트

1~3부에 걸쳐 살펴본 기준을 바탕으로, 2026년 AI 시스템 설계 시 **Python/TypeScript · Go · Rust** 를 어디에 배치할지 한눈에 정리한다.

| 프로젝트 성격 및 병목 지점 | 권장 선택 | 핵심 이유 |
| :--- | :---: | :--- |
| 모델 학습·실험·노트북 프로토타이핑 | **Python** | PyTorch·ML 라이브러리 생태계 독점, 하위 연산은 Rust 코어가 가속 |
| 웹 프론트엔드·인터랙티브 대시보드 | **TypeScript** | 브라우저 생태계·UI 컴포넌트·Full-stack 웹 생산성 최적 |
| 멀티 에이전트 서버·LLM 게이트웨이·MCP 서버 | **Go** | GMP 동시성, `context` 취소 전파, 초고속 검증 루프, 단일 바이너리 배포 |
| 사내 CLI·컨테이너 사이드카·인프라 자동화 | **Go** | `CGO_ENABLED=0` 크로스 컴파일, 낮은 리뷰 피로도, 빠른 에이전트 수정 |
| 토크나이저·벡터 DB·추론 엔진·고처리량 데이터 코어 | **Rust** | GC 없는 예측 가능한 저지연, 최소 메모리 점유율, PyO3/NAPI-RS 연동 |
| 비신뢰 에이전트 코드 격리·금융/보안 임계 모듈 | **Rust** | `enum`/타입 전수 검사, 메모리·스레드 안전성 컴파일 타임 수학적 증명 |

---

## 마치며

AI 시대의 프로그래밍 언어 선택은 더 이상 "어떤 문법이 손에 익었는가"만의 문제가 아니다.

- **[1부(#1)](/posts/ai-era-go-and-rust-part1/)**: 코드 작성 비용이 사라진 시대의 병목은 **기계 검증 가능성과 운영 효율**이다.
- **[2부(#2)](/posts/ai-era-go-and-rust-part2/)**: **Go** 는 단순한 문법·초고속 피드백·GMP 동시성·Green Tea GC·`testing/synctest` 로 에이전트 오케스트레이션 계층을 지배한다.
- **3부(#3)**: **Rust** 는 `rustc` 라는 강력한 수학적 검증기와 Zero-cost 성능으로 Python·JS·AI 인프라의 바닥 계층을 다시 쓰고 있다.

당신의 다음 프로젝트에서 에이전트에게 믿고 맡길 검증 안전망을 고를 때, **“단순함과 속도의 Go”** 와 **“엄격함과 코어 성능의 Rust”** 를 적재적소에 배치해 보길 권한다.

---

## 참고 자료

- [Rust 1.85.0 & Rust 2024 Edition Announcement](https://blog.rust-lang.org/2025/02/20/Rust-1.85.0/)
- [Rust 1.90.0 Release Notes (LLD Default Linker & Workspace Publish)](https://blog.rust-lang.org/2025/09/18/Rust-1.90.0/)
- [The Rustonomicon & Rust Clippy Lints](https://doc.rust-lang.org/clippy/)
- [Astral - uv & ruff Architecture](https://docs.astral.sh/)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [AWS Firecracker MicroVM](https://firecracker-microvm.github.io/)
