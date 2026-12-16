+++
date = '{{ .Date }}'
# 본문을 수정한 경우에만 아래 항목에 실제 수정 일시를 입력하세요.
# lastmod = '{{ .Date }}'
draft = true
title = '{{ replace .File.ContentBaseName "-" " " | title }}'
+++
