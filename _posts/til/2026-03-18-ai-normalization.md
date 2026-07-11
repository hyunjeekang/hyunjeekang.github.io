---
layout: post
title: "Normalization : 정규화"
date: 2026-03-18 00:00:00 +0900
permalink: /blog/ai-normalization/
tags: ["ai"]
source_path: "ai/normalization.md"
last_modified_at: 2026-03-18
math: false
---

값의 범위를 조율하는 과정 자체<br/>
*표준화 : 평균 0, 표준편차 1로 정규화 하는 것<br/>


### 정규화의 필요성

만약
- 변수1 : 키 100cm ~ 200cm
- 변수 2: 몸무게 10kg ~ 100kg<br/>
이렇게 데이터 범위가 다른 경우 경사하강법 사용 시 불리<br/>

따라서<br/>
- 변수1 : 키 0 ~ 1 범위
- 변수2 : 몸무게 0 ~ 1 범위<br/>

이런식으로 정규화를 해줘야 한다


### 