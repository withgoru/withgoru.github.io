# 2026년 12월 16일 첫 공개 점검

운영 사이트에서 대표 글 세 편을 모두 열 수 있었다. 세 질문으로 각각 웹 검색을 한 번 실행하고, 각 응답에서 처음 반환된 결과 10개씩을 확인했다. **30개 결과에 `withgoru.github.io`는 없었다.** 이 관찰만으로 검색엔진의 색인 여부나 AI 답변의 인용 횟수를 판단할 수 없다.

## 운영과 로컬 빌드 비교

22시 43분 KST에 확인한 [운영 사이트맵](https://withgoru.github.io/sitemap.xml)에 글 33편이 있었고 [평가 질문 30개](../scripts/ai_questions.csv)의 대상 글이 모두 포함됐다. 아래 세 글에서 HTTP 200 응답과 자기 주소를 가리키는 canonical을 확인했다.

| 점검 대상 | 운영 HTML | 로컬 프로덕션 빌드 |
|---|---|---|
| [Git Merge와 Rebase](https://withgoru.github.io/posts/pro-git-internals-ch3-part3/) | 기본 공유 이미지, `#answer` 없음 | 글별 PNG, `#answer` 있음 |
| [RAG와 파인튜닝](https://withgoru.github.io/posts/ai-literacy-part4/) | 기본 공유 이미지, `#answer` 없음 | 글별 PNG, `#answer` 있음 |
| [Go와 Rust](https://withgoru.github.io/posts/ai-era-go-and-rust-part1/) | 기본 공유 이미지, `#answer` 없음 | 글별 PNG, `#answer` 있음 |

## 검색 표본

브랜드나 도메인 조건을 붙이지 않고 아래 질문을 그대로 검색했다. 표의 번호는 이번 웹 검색 도구가 돌려준 순서다. 이 표본은 수동으로 기록했다. [주간 자동 점검](ai-monitoring.md)은 운영 사이트 상태를 확인한다.

1. Git에서 Merge와 Rebase는 언제 선택해야 할까?
2. 사내 규정에 답하는 챗봇을 만들 때 RAG와 파인튜닝 중 무엇을 선택할까?
3. AI로 백엔드를 개발할 때 Go와 Rust 중 어떤 언어를 선택할까?

<details>
<summary>질문별로 확인한 검색 결과 10개</summary>

| 번호 | Merge와 Rebase | RAG와 파인튜닝 | Go와 Rust |
|---:|---|---|---|
| 1 | [web.stanford.edu](https://web.stanford.edu/class/cs45/lectures/9-version-control.pdf#page=75) | [blog.hancom.com](https://blog.hancom.com/rag-vs-finetuning-preprocessing-tool/) | [www.ozercemkelahmet.com](https://www.ozercemkelahmet.com/articles/go-for-ai) |
| 2 | [42jerrykim.github.io](https://42jerrykim.github.io/post/git/merge-vs-rebase-choosing-criteria/) | [buw.co.kr](https://buw.co.kr/insights/ai-software/rag-vs-fine-tuning/) | [www.ryzlabs.com](https://www.ryzlabs.com/guides/go-vs-rust) |
| 3 | [www.youtube.com](https://www.youtube.com/watch?v=k32vCDCa5kw) | [note.com](https://note.com/stellacreation/n/nb7a004792d0c?hl=ko) | [rusttutorial.org](https://rusttutorial.org/ko/rust-or-go/) |
| 4 | [web.stanford.edu](https://web.stanford.edu/class/cs45/lectures/9-version-control.notes.pdf#page=7) | [www.kmworks.co.kr](https://www.kmworks.co.kr/ai-tech-lab/fine-tuning-vs-rag-vs-prompt/) | [github.com](https://github.com/linode/docs/blob/develop/docs/guides/development/go/golang-vs-rust/index.md) |
| 5 | [k940618.tistory.com](https://k940618.tistory.com/214) | [www.team-ai.kr](https://www.team-ai.kr/ko/guides/rag-for-enterprise) | [rimma.dev](https://rimma.dev/library/stack/go-vs-rust) |
| 6 | [www.atlassian.com](https://www.atlassian.com/ko/git/tutorials/merging-vs-rebasing) | [ontologyaimap.com](https://ontologyaimap.com/prompting-vs-rag-vs-fine-tuning-decision/) | [kdy1.dev](https://kdy1.dev/2026-9-11-ai-and-programming-language-kr) |
| 7 | [noah-vlog.tistory.com](https://noah-vlog.tistory.com/22) | [a-i-study.com](https://a-i-study.com/921_%EC%82%AC%EB%82%B4%EA%B7%9C%EC%A0%95%EC%A7%91-RAG-%EC%B1%97%EB%B4%87-%EC%A0%9C%EC%9E%91%EA%B8%B0) | [schoolofweb.net](https://schoolofweb.net/ko/posts/rust-vs-go/) |
| 8 | [ilboard.tistory.com](https://ilboard.tistory.com/15) | [kitdi.net](https://kitdi.net/blog/llm-fine-tuning-vs-rag) | [rustify.rs](https://rustify.rs/articles/rust-vs-go-backend-2026) |
| 9 | [www.hmapps.kr](https://www.hmapps.kr/blog/git-collaboration-guide) | [ask-us.co.kr](https://ask-us.co.kr/aibook) | [saurabhshukla.com](https://saurabhshukla.com/blog/go-vs-rust-for-ai-infrastructure-a-practical-cto-guide) |
| 10 | [devomni.tistory.com](https://devomni.tistory.com/entry/Git-%EB%A6%AC%EB%B2%A0%EC%9D%B4%EC%8A%A4Rebase-vs-%EB%A8%B8%EC%A7%80Merge-%EB%B8%8C%EB%9E%9C%EC%B9%98-%EC%A0%84%EB%9E%B5%EC%9D%98-%EC%98%AC%EB%B0%94%EB%A5%B8-%EC%84%A0%ED%83%9D-%EA%B0%80%EC%9D%B4%EB%93%9C) | [bizable.net](https://bizable.net/post/company-knowledge-ai-chatbot/) | [trustanelabs.com](https://trustanelabs.com/blog/golang-vs-rust-for-backend/) |

</details>

## 집계 기준

12월 7~13일 Google 생성형 검색의 노출·클릭·CTR, Bing 인용 수는 미측정이다. OpenAI·Claude 웹 검색 API도 실행하지 않았다. 첫 관측값이 들어오는 주부터 각 지표의 추이를 비교한다. 위 검색 표본은 인용률 계산에 넣지 않는다.
