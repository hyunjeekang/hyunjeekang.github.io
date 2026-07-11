# hyunjee.log

GitHub Pages blog for technical notes, algorithm write-ups, project logs, and development retrospectives.

## Local setup

```bash
bundle install
bundle exec jekyll serve
```

## Writing

New writing can go in `_posts` with any combination of tags.

```md
---
layout: post
title: "Post title"
date: 2026-07-11 00:00:00 +0900
tags: [retrospective, project, spring]
---
```

Imported notes live in `_posts/til` and are tagged by their topic.
Run `python3 scripts/import_til.py` after adding a new tag if you want its `/tags/<tag>/` page generated locally before publishing.

## Import notes

The source note repository is expected at `../til`.

```bash
python3 scripts/import_til.py
```

Tracked Markdown notes are published into `_posts/til`. Untracked Markdown notes are copied into `_drafts` with `published: false`.
