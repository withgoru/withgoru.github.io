+++
date = '{{ .Date }}'
# 본문을 수정한 경우에만 아래 항목에 실제 수정 일시를 입력하세요.
# lastmod = '{{ .Date }}'
# 연재 글에만 해당하는 안내 페이지의 파일명과 순서, 질문을 지정하세요.
# series = 'git-internals'
# seriesOrder = 1
# seriesQuestion = 'Git은 파일의 변경 이력을 어떻게 저장할까?'
draft = true
title = '{{ replace .File.ContentBaseName "-" " " | title }}'
# 검색과 공유 화면, 글 제목 아래에 표시할 설명
description = ''
# summary = '글 목록에서 보여 줄 짧은 결론이나 판단 기준'
# socialTitle = '공유 이미지에 사용할 짧은 제목'
categories = ['Engineering']
tags = []
ShowToc = true
TocOpen = false
+++

## 독자가 해결하려는 질문은 무엇인가? {#answer}

<!-- 첫 문장에 결론을 쓰고, 적용 조건과 예외를 덧붙이세요.
     근거가 되는 원문은 해당 문단에서 링크하세요. -->

## 선택 기준

<!-- 구체적인 상황을 예로 들어 선택의 이유와 한계를 설명하세요. -->

## 확인 방법

<!-- 직접 확인한 환경, 재현 절차와 결과를 기록하세요. 필요 없는 절은 지우세요. -->

## 참고 자료

<!-- 공식 문서나 논문 등 직접 확인한 출처를 정리하세요. -->
