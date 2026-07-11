---
layout: post
title: "[python] `for-else`"
date: 2026-01-21 00:00:00 +0900
permalink: /blog/python-python-for-else/
tags: ["python"]
source_path: "python/python-for-else.md"
last_modified_at: 2026-01-21
math: false
---

for 루프 안에서

1. `break` 만난 경우 : `else` 실행 **x**
2. `break` 만나지 않은 경우 : `else` 실행 **o**

```python
for n in data:
    if n == target:
        break
else:
    print("못 찾을 경우 print된다")
```
