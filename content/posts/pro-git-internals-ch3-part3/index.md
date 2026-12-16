+++
date = '2026-11-24T09:00:00+09:00'
lastmod = '2026-12-16T15:17:00+09:00'
draft = false
title = 'Git Rebase 원리 #6: 패치 재적용과 Merge 비교'
description = '두 브랜치의 커밋 그래프로 Merge와 Rebase를 비교하고, --onto로 일부 커밋만 옮기는 방법과 공유 이력을 다시 쓸 때 생기는 문제를 살펴본다.'
summary = '동료가 이미 기반으로 삼은 커밋은 Merge로 보존하고, 혼자 작업한 커밋은 필요에 따라 Rebase로 정리한다. 두 방식의 차이를 커밋 ID와 파일 내용으로 확인한다.'
series = 'git-internals'
seriesOrder = 6
seriesQuestion = 'Merge와 Rebase는 언제 선택할까?'
tags = ['Git', 'ProGit', 'VCS', 'Internals', 'Engineering']
categories = ['Engineering']
ShowToc = true
TocOpen = false
+++

## Git에서 Merge와 Rebase는 언제 선택할까? {#answer}

**동료가 내 커밋을 바탕으로 작업하고 있다면 Merge로 기존 이력을 유지한다.** 혼자 작업한 브랜치를 최신 기준 브랜치 위에 한 줄로 정리하려면 Rebase가 적합하다. Rebase로 커밋의 부모가 바뀌면 변경 내용이 같아도 커밋 ID가 달라진다.

가령 동료가 내 커밋 `C4` 위에 기능을 추가했다고 하자. 내가 `C4`를 `C4′`로 다시 만들어 원격 브랜치를 덮어써도 동료의 커밋은 여전히 원래 `C4`를 부모로 둔다. [Pro Git 3.6](https://git-scm.com/book/en/v2/Git-Branching-Rebasing)이 공유 이력을 다시 쓰지 말라고 권하는 이유다.

| 현재 상황 | 선택 | 확인할 점 |
| --- | --- | --- |
| 여러 사람이 같은 브랜치에서 작업한다 | Merge | 이미 공유한 커밋의 ID를 유지한다. |
| 아직 공유하지 않은 작업을 제출하기 전이다 | Rebase | 충돌을 해결한 뒤 테스트를 다시 실행한다. |
| 기준 브랜치가 작업 브랜치의 직계 조상이다 | `git merge --ff-only` | 브랜치 포인터만 이동한다. 이력이 갈라졌다면 명령이 실패한다. |

브랜치가 어떤 원격 브랜치를 추적하는지 헷갈린다면 [지난 글의 업스트림 설명]({{< ref "/posts/pro-git-internals-ch3-part2" >}})을 먼저 읽어 보자.

## 1. Rebase의 내부 동작 원리: 패치 추출과 히스토리 재작성 (Pro Git 3.6)

### 기본 Rebase의 4단계 메커니즘 (`C4` → `C4'`)

공통 조상 `C2`에서 분기해 `master`는 `C3`으로, `experiment`는 `C4`로 나아간 상황을 떠올려 보자. 3-Way Merge를 사용하면 `C3`과 `C4`를 합친 새 병합 커밋 `C5`가 생긴다. 반면 `git rebase`를 사용하면 `C4`에서 만든 변경 패치를 떼어내어 그대로 `C3` 위에 다시 쌓을 수 있다.

두 결과를 직접 비교하려면 위처럼 분기한 연습용 저장소에서 먼저 병합 결과를 별도 브랜치에 남겨 두자.

```bash
git switch -c merged master
git merge --no-ff experiment -m "C5"
git switch experiment
git rebase master
```

이 예제에서 일어나는 변화를 커밋 그래프 기준으로 나누면 다음과 같다.

1. 두 브랜치의 공통 조상 `C2`를 찾는다.
2. `experiment`에만 있는 커밋 `C4`가 어떤 변경을 도입했는지 확인한다.
3. `master`의 끝인 `C3`을 새 출발점으로 삼는다.
4. `C4`의 변경을 적용해 부모가 `C3`인 새 커밋 `C4′`를 만든다. `experiment`는 이제 `C4′`를 가리킨다.

여기서 ‘패치 재적용’은 변경을 설명하는 표현이다. [Git의 Rebase 구현 문서](https://git-scm.com/docs/git-rebase)에서 설명하듯 `apply` 방식은 패치를 만들고, `merge` 방식은 커밋과 파일 전체를 이용한다.

이제 `master`에서 다음 명령을 실행하면 `C3`에서 `C4′`로 포인터가 이동한다. [`--ff-only` 옵션](https://git-scm.com/docs/git-merge)은 이 이동이 가능한 경우에만 병합을 허용한다.

```bash
$ git checkout master
$ git merge --ff-only experiment
```

**파일 내용과 커밋 이력을 따로 확인해 보자.** Git 2.50.1에서 두 브랜치가 서로 다른 파일을 하나씩 추가한 예제로 비교했다.

```bash
git diff --exit-code merged experiment
git rev-parse 'merged^{tree}' 'experiment^{tree}'
git log --all --oneline --graph
```

`git diff`는 출력 없이 종료 코드 0을 반환했고 두 트리 ID는 같았다. 로그에서 `merged`의 마지막 커밋은 부모가 둘이고 `experiment`의 마지막 커밋은 부모가 하나였다. 충돌을 서로 다르게 해결하면 최종 파일 내용도 달라질 수 있다.

### 고급 Rebase: `--onto` 옵션과 체크아웃 생략 단축 문법

Rebase는 단순히 현재 브랜치 전체를 다른 브랜치 끝으로 옮기는 것 외에도, **`--onto`** 옵션을 통해 특정 분기 지점 이후의 커밋만 정밀하게 오려 내어 전혀 다른 줄기에 붙일 수 있다.

`master`에서 서버 작업용 `server` 브랜치를 따서 `C3`, `C4`를 커밋한 뒤, 그 위에서 클라이언트 작업용 `client` 브랜치를 다시 따서 `C8`, `C9`를 만들고, 이후 `server`로 돌아와 `C10`을 추가한 3단 중첩 구조를 가정해 보자. 이때 아직 미완성인 `server` 코드는 보류하고 **`client`의 변경 사항(`C8`, `C9`)만 먼저 `master`에 릴리즈**하고 싶다면 다음과 같이 실행한다.

```bash
$ git rebase --onto master server client
```

이 명령은 Git에게 "**`client` 브랜치를 대상으로 삼되, `server` 브랜치에서 갈라져 나온 이후의 패치(`C8`, `C9`)만 추출해서 마치 처음부터 `master`(`C6`)에서 분기했던 것처럼 그 위에 다시 적용하라**"고 지시한다.

```bash
# 1. master를 client(C8', C9')로 Fast-forward
$ git checkout master
$ git merge client

# 2. 이후 server 테스트가 끝나면 별도 체크아웃 없이 바로 master 위로 rebase
# 문법: git rebase <basebranch> <topicbranch>
$ git rebase master server

# 3. master를 server 위로 Fast-forward 후 불필요한 토픽 브랜치 정리
$ git checkout master
$ git merge server
$ git branch -d client
$ git branch -d server
```

특히 `git rebase master server`처럼 베이스 브랜치와 토픽 브랜치를 나란히 넘기면 `git checkout server`를 생략하고 한 번에 리베이스할 수 있다.

{{< figure src="rebase-internals.svg" alt="Git Rebase 내부 동작(C4에서 C4' 재적용, --onto)과 공개 커밋 강제 푸시 참사 및 patch-id 기반 복구 다이어그램" caption="기본 Rebase와 --onto 옵션의 커밋 재적용 구조, 그리고 공개 커밋 강제 푸시 시 일반 Merge 참사와 patch-id 기반 Rebase 복구 비교 (Pro Git 3.6 재구성)" width="820" height="560" >}}

---

## 2. Rebase의 위험성(The Perils of Rebasing)과 복구 메커니즘

Rebase는 히스토리를 아름답게 다듬는 강력한 도구이지만, 잘못 사용하면 협업 저장소 전체를 혼란에 빠뜨린다. 이를 막기 위한 절대 원칙이 존재한다.

### Rebase의 절대 원칙 (The Golden Rule)

> **"이미 자신의 저장소 바깥으로 나가 다른 사람들이 기반 작업(Base)을 쌓았을 가능성이 있는 커밋은 절대로 Rebase하지 마라."**

앞서 보았듯 Rebase는 기존 커밋을 수정하는 것이 아니라 **기존 커밋을 버리고(`Abandon`) 해시가 다른 비슷한 새 커밋을 생성**한다. 만약 내가 이미 서버에 푸시한 커밋을 동료가 Pull해 그 위에서 새 커밋을 만들었는데, 뒤늦게 내가 로컬에서 그 커밋들을 Rebase한 뒤 강제 푸시(`git push --force`)해 버리면 히스토리가 꼬이기 시작한다.

### 강제 푸시(`git push --force`)가 부르는 중복 커밋 참사

위 다이어그램 하단 왼쪽(A)을 따라가며 실제로 어떤 재앙이 일어나는지 확인해 보자.

1. 내가 중앙 서버(`teamone`)에서 `C1`을 Clone해 작업을 시작했다. 그사이 동료가 작업 커밋 `C4`와 병합 커밋 `C6`을 서버에 푸시했다.
2. 나는 동료의 변경분을 Fetch해 내 작업(`C2`, `C3`)과 합친 Merge 커밋 `C7`을 만들었다. 이때 내 히스토리는 동료가 올린 `C4`와 `C6`을 부모로 물고 있다.
3. 그런데 동료가 방금 자신이 푸시한 이력이 마음에 들지 않아 **로컬에서 `C4`, `C6`을 `C4'` 하나로 Rebase한 뒤 `git push --force`로 서버 히스토리를 덮어써 버렸다.**
4. 이 상태에서 내가 `git pull --no-rebase`로 병합하면 이전 이력이 다시 합쳐진다. Git 입장에서는 내 `C7` 아래에 여전히 살아 있는 `C4`, `C6`과 서버에서 새로 받은 `C4'`가 서로 다른 SHA-1 해시를 가진 별개의 커밋이므로, **양쪽을 모두 합치는 새로운 Merge 커밋 `C8`을 만들어 버린다.**

그 결과 `git log`를 조회하면 작성자와 날짜, 커밋 메시지, 심지어 수정 내용까지 동일한 `C4`와 `C4'` 커밋이 히스토리에 두 번 나란히 기록된다. 설상가상으로 내가 이 `C8`을 다시 서버에 Push하면 동료가 애써 정리해 지웠던 `C4`, `C6` 커밋이 중앙 서버에 다시 부활해 팀 전체를 혼란에 빠뜨린다.

### Rebase를 Rebase로 덮기: `patch-id`와 `git pull --rebase`

만약 동료의 강제 푸시로 이런 난처한 상황에 처했다면, 먼저 작업 브랜치의 백업을 만들고 `git fetch teamone`으로 원격 상태를 확인한다. 이 예제처럼 동료가 같은 패치를 새 커밋으로 다시 만들었다면 `git rebase teamone/master`로 내 변경만 다시 적용할 수 있다.

Git이 이미 버려진 커밋 `C4`와 새로 쓰인 `C4'`가 본질적으로 같은 작업이라는 사실을 어떻게 알아낼 수 있을까? Git은 커밋 전체 객체의 SHA-1 해시 외에도 **해당 커밋이 도입한 순수 패치(Diff) 내용만을 기준으로 계산하는 체크섬**인 `patch-id`를 함께 계산하기 때문이다.

동료의 강제 푸시 이후 `git rebase teamone/master`를 실행하면 Git은 내부적으로 다음 네 단계를 수행한다.

1. 내 로컬 브랜치(`C7`)에만 고유하게 존재하는 커밋 집합(`C2`, `C3`, `C4`, `C6`, `C7`)을 추린다.
2. 기본 Rebase에서는 병합 커밋 `C6`과 `C7`을 제외한다(`C2`, `C3`, `C4`).
3. 각 커밋의 `patch-id`를 대상 브랜치(`teamone/master`의 `C4'`)와 대조해, 이미 상대 브랜치에 재작성되어 반영된 커밋(`C4`)은 건너뛰고 진짜 내 작업만 남긴다(`C2`, `C3`).
4. 남은 내 커밋들만 `teamone/master`(`C4'`) 위로 깔끔하게 다시 적용해 `C2' ← C3'`를 만든다.

단, 이 자동 중복 제거는 `C4`와 `C4'`의 패치가 사실상 동일할 때만 동작한다. 동료가 Rebase 도중 내용을 크게 고쳐 `patch-id`가 달라졌다면 중복을 감지하지 못해 충돌이 날 수 있다. 매번 `git pull` 실행 시 Merge 대신 Rebase를 기본값으로 쓰고 싶다면 아래와 같이 설정할 수 있다.

```bash
# 특정 Pull 시에만 Rebase 사용
$ git pull --rebase

# 전역 기본 동작을 pull --rebase로 고정
$ git config --global pull.rebase true
```

---

## 3. Rebase vs Merge: 히스토리를 바라보는 두 가지 철학

그렇다면 결국 **Merge**와 **Rebase** 중 무엇을 써야 할까? Pro Git은 이 질문이 단순한 우열 문제가 아니라 "**커밋 히스토리를 무엇으로 정의할 것인가**"라는 두 가지 관점의 차이라고 설명한다.

| 관점 | 커밋 히스토리의 의미 | 선호 전략 |
| :--- | :--- | :--- |
| **역사적 기록(Record)** | 저장소 히스토리는 **실제로 일어난 일의 사실적 기록**이다. 투박한 병합 커밋과 시행착오의 흔적 역시 후대를 위해 고스란히 보존되어야 하며, 역사를 수정하는 것은 거짓을 쓰는 것과 같다. | **Merge** |
| **정제된 이야기(Story)** | 커밋 히스토리는 **프로젝트가 어떻게 만들어졌는지에 대한 서사**다. 책의 초고를 그대로 출간하지 않듯, 개발 중의 자잘한 실수와 지저분한 과정은 다듬어 미래의 동료가 읽기 좋은 직관적인 흐름을 남겨야 한다. | **Rebase** |

**내 작업은 공유하기 전에 정리하고, 동료가 이미 참조한 커밋의 이력은 보존한다.**

---

## 마치며

이로써 총 3부작에 걸쳐 **Pro Git 3장**(Git Branching) 전체를 완주했다.

- **1부 (`#4`)**: `.git/refs/heads/` 안의 **41바이트 파일**인 브랜치 포인터와 `HEAD`, 그리고 직계 조상 여부에 따라 갈리는 **Fast-forward** vs **3-Way Merge**의 동작 원리
- **2부 (`#5`)**: `--merged`/`--no-merged` 관리 기법, **Long-Running / Topic 브랜칭 워크플로우**, 그리고 서버의 북마크인 **리모트 트래킹 브랜치**(`origin/master`)와 업스트림 추적
- **3부 (`#6`)**: 패치 추출·재적용으로 선형 이력을 만드는 **`git rebase`**(`--onto`), 공개 커밋 재작성을 금지하는 **Golden Rule**, 그리고 `patch-id`를 활용한 **`git pull --rebase`** 복구 메커니즘

Git 브랜치와 병합·리베이스의 내부 동작을 머릿속 객체 그래프로 그릴 수 있게 되었다면, 이제 어떤 복잡한 협업 시나리오나 충돌 앞에서도 당황하지 않고 원하는 상태로 저장소를 제어할 수 있다.

---

## 참고 자료

- [Scott Chacon & Ben Straub, *Pro Git* 2nd Edition - 3.6 Git Branching - Rebasing](https://git-scm.com/book/en/v2/Git-Branching-Rebasing)
