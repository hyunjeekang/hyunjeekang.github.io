#!/usr/bin/env python3
from __future__ import annotations

import json
import posixpath
import re
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT.parent / "til").resolve()
TIL_POSTS_DIR = ROOT / "_posts" / "til"

CATEGORIES = {
    "ai": "AI",
    "algorithm": "Algorithm",
    "db": "DB",
    "git": "Git",
    "java": "Java",
    "javascript": "JavaScript",
    "os": "OS",
    "python": "Python",
    "spring": "Spring",
    "web-backend": "Web Backend",
}

TAG_DESCRIPTIONS = {
    "ai": "AI와 머신러닝 노트입니다.",
    "algorithm": "알고리즘 개념과 풀이 기록입니다.",
    "db": "데이터베이스 관련 기록입니다.",
    "git": "Git 사용 기록입니다.",
    "java": "Java 언어와 JVM 관련 기록입니다.",
    "javascript": "JavaScript 관련 기록입니다.",
    "os": "운영체제 관련 기록입니다.",
    "python": "Python 관련 기록입니다.",
    "spring": "Spring 생태계 관련 기록입니다.",
    "web-backend": "Servlet, JSP, MVC 등 웹 백엔드 기록입니다.",
}

HEADING_RE = re.compile(r"^\s*#\s+(.+?)\s*#*\s*$", re.MULTILINE)
MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\((\.{0,2}/?images/[^)]+)\)")
HTML_SRC_RE = re.compile(r"(src\s*=\s*)([\"'])(\.\.?/images/([^\"']+))\2")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+?\.md)(#[^)]+)?\)")
TAGS_LINE_RE = re.compile(r"^tags:\s*\[(.*?)\]\s*$", re.MULTILINE)
DATA_TAG_RE = re.compile(r"^\s*-\s*slug:\s*([a-z0-9-]+)\s*$", re.MULTILINE)


def run_git(args: list[str]) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(SOURCE), *args],
        check=False,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def yaml_list(values: list[str]) -> str:
    return "[" + ", ".join(yaml_string(value) for value in values) + "]"


def clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def title_from_content(content: str, fallback_slug: str) -> str:
    match = HEADING_RE.search(content)
    if match:
        return re.sub(r"<[^>]+>", "", match.group(1)).strip()
    return fallback_slug.replace("-", " ").replace("_", " ").title()


def strip_first_h1(content: str) -> str:
    return HEADING_RE.sub("", content, count=1).lstrip()


def last_modified(path: str) -> str:
    dates = run_git(["log", "-1", "--format=%cs", "--", path])
    if dates:
        return dates[0]
    stat = (SOURCE / path).stat()
    return datetime.fromtimestamp(stat.st_mtime).date().isoformat()


def has_math(content: str) -> bool:
    return "$" in content or "\\(" in content or "\\[" in content


def image_url(image_path: str) -> str:
    normalized = image_path.strip().lstrip("./")
    if normalized.startswith("../"):
        normalized = normalized[3:]
    if normalized.startswith("images/"):
        normalized = normalized[len("images/") :]
    return "{{ '/assets/images/til/" + normalized + "' | relative_url }}"


def rewrite_images(content: str) -> str:
    def replace_md(match: re.Match[str]) -> str:
        alt, target = match.groups()
        return f"![{alt}]({image_url(target)})"

    def replace_html(match: re.Match[str]) -> str:
        prefix, quote, target, _ = match.groups()
        return f"{prefix}{quote}{image_url(target)}{quote}"

    content = MD_IMAGE_RE.sub(replace_md, content)
    return HTML_SRC_RE.sub(replace_html, content)


def post_slug(path: str) -> str:
    category, filename = path.split("/", 1)
    return f"{category}-{Path(filename).stem}"


def build_permalink_map(paths: list[str]) -> dict[str, str]:
    return {path: f"/blog/{post_slug(path)}/" for path in paths}


def rewrite_links(content: str, current_path: str, permalinks: dict[str, str]) -> str:
    current_dir = posixpath.dirname(current_path)

    def replace(match: re.Match[str]) -> str:
        text, target, anchor = match.groups()
        if "://" in target:
            return match.group(0)
        if target.startswith("/"):
            resolved = posixpath.normpath(target.lstrip("/"))
        else:
            resolved = posixpath.normpath(posixpath.join(current_dir, target))
        permalink = permalinks.get(resolved)
        if not permalink:
            return match.group(0)
        suffix = anchor or ""
        return f"[{text}]({{{{ '{permalink}' | relative_url }}}}{suffix})"

    return MD_LINK_RE.sub(replace, content)


def tags_for_path(path: str) -> list[str]:
    category = path.split("/", 1)[0]
    tags = [category]
    if category in {"spring", "web-backend", "db"}:
        tags.append("backend")
    return tags


def front_matter(path: str, content: str, draft: bool = False) -> str:
    category = path.split("/", 1)[0]
    slug = post_slug(path)
    modified = last_modified(path)
    title = title_from_content(content, Path(path).stem)
    lines = [
        "---",
        "layout: post",
        f"title: {yaml_string(title)}",
        f"date: {modified} 00:00:00 +0900",
        f"permalink: /blog/{slug}/",
        f"tags: {yaml_list(tags_for_path(path))}",
        f"source_path: {yaml_string(path)}",
        f"last_modified_at: {modified}",
        f"math: {str(has_math(content)).lower()}",
    ]
    if draft:
        lines.append("published: false")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def post_filename(path: str) -> str:
    return f"{last_modified(path)}-{post_slug(path)}.md"


def import_note(path: str, destination: Path, permalinks: dict[str, str], draft: bool = False) -> None:
    source_file = SOURCE / path
    content = source_file.read_text(encoding="utf-8")
    body = strip_first_h1(content)
    body = rewrite_images(body)
    body = rewrite_links(body, path, permalinks)
    output = destination / (f"draft-{post_slug(path)}.md" if draft else post_filename(path))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(front_matter(path, content, draft=draft) + body, encoding="utf-8")


def copy_images() -> int:
    source_images = SOURCE / "images"
    target_images = ROOT / "assets/images/til"
    clean_dir(target_images)
    if not source_images.exists():
        return 0
    count = 0
    for item in source_images.rglob("*"):
        if item.is_file():
            relative = item.relative_to(source_images)
            target = target_images / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            count += 1
    return count


def tag_description(tag: str) -> str:
    return TAG_DESCRIPTIONS.get(tag, f"#{tag} 태그가 달린 글입니다.")


def collect_tags_from_posts() -> set[str]:
    tags: set[str] = set()
    for post in (ROOT / "_posts").rglob("*.md"):
        content = post.read_text(encoding="utf-8")
        match = TAGS_LINE_RE.search(content)
        if not match:
            continue
        for raw_tag in match.group(1).split(","):
            tag = raw_tag.strip().strip("\"'")
            if tag:
                tags.add(tag)
    return tags


def collect_tags_from_data() -> set[str]:
    data_file = ROOT / "_data" / "tags.yml"
    if not data_file.exists():
        return set()
    content = data_file.read_text(encoding="utf-8")
    return set(DATA_TAG_RE.findall(content))


def write_tag_pages(paths: list[str]) -> None:
    tags_dir = ROOT / "tags"
    tags_dir.mkdir(parents=True, exist_ok=True)

    existing_generated = [path for path in tags_dir.iterdir() if path.is_dir()]
    for path in existing_generated:
        shutil.rmtree(path)

    used_tags = sorted(
        {tag for path in paths for tag in tags_for_path(path)}
        | collect_tags_from_posts()
        | collect_tags_from_data()
    )
    for tag in used_tags:
        page_dir = tags_dir / tag
        page_dir.mkdir(parents=True, exist_ok=True)
        content = "\n".join(
            [
                "---",
                "layout: tag",
                f"title: {yaml_string('#' + tag)}",
                f"tag: {yaml_string(tag)}",
                f"description: {yaml_string(tag_description(tag))}",
                f"permalink: /tags/{tag}/",
                "---",
                "",
            ]
        )
        (page_dir / "index.html").write_text(content, encoding="utf-8")


def reset_legacy_til_pages() -> None:
    remove_path(ROOT / "_til")
    remove_path(ROOT / "_drafts" / "spring")
    remove_path(ROOT / "til")


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"TIL source repository not found: {SOURCE}")

    tracked = [
        path
        for path in run_git(["ls-files", "*.md"])
        if path != "README.md" and path.split("/", 1)[0] in CATEGORIES
    ]
    untracked = [
        path
        for path in run_git(["ls-files", "--others", "--exclude-standard", "*.md"])
        if path != "README.md" and path.split("/", 1)[0] in CATEGORIES
    ]

    all_paths = sorted(set(tracked + untracked))
    permalinks = build_permalink_map(all_paths)

    reset_legacy_til_pages()
    clean_dir(TIL_POSTS_DIR)
    for draft in (ROOT / "_drafts").glob("til-*.md"):
        draft.unlink()
    for draft in (ROOT / "_drafts").glob("draft-*.md"):
        draft.unlink()
    (ROOT / "_drafts").mkdir(exist_ok=True)
    image_count = copy_images()

    for path in sorted(tracked):
        import_note(path, TIL_POSTS_DIR, permalinks)

    for path in sorted(untracked):
        import_note(path, ROOT / "_drafts", permalinks, draft=True)

    write_tag_pages(tracked)

    print(f"Imported {len(tracked)} notes into _posts/til.")
    print(f"Copied {image_count} local images.")
    if untracked:
        print(f"Kept {len(untracked)} untracked notes in _drafts: {', '.join(untracked)}")
    print(f"Imported at {date.today().isoformat()}.")


if __name__ == "__main__":
    main()
