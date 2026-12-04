#!/usr/bin/env python3
"""growth-wiki-hitl PR Gate（只用 Python 標準函式庫）。

用法：python3 -B .github/scripts/check_pr_gate.py [--root <repo 目錄>]
exit 0 表示通過；exit 1 表示有違規。契約說明見 SCHEMA.md。

frontmatter 只接受 YAML 的一個嚴格子集；看不懂的寫法一律拒收，
避免 Gate 通過、HatWiki build 卻解析出不同結果。
"""

import argparse
import datetime
import json
import os
import re
import sys
from urllib.parse import urlsplit

CONTENT_DIRS = ("questions", "cases", "platforms", "strategies")
ROOT_ENTRIES = ("overview.md", "SCHEMA.md")
ROOT_FILES = ROOT_ENTRIES + ("README.md", ".gitignore")
NAV_TYPES = {"overview.md": "Overview", "SCHEMA.md": "Documentation"}
STATUSES = ("draft", "stable", "deprecated")
SKIP_NAMES = {".git", ".DS_Store", "__pycache__"}

REQUIRED_SECTIONS = (
    ("結論與適用條件", r"結論與適用條件"),
    ("支持證據與來源", r"支持證據"),
    ("目前證據還沒證明什麼（Open Gaps）", r"Open Gaps|還沒證明"),
    ("演進與取代紀錄", r"演進與取代紀錄"),
)

LOCAL_PATH_PATTERNS = (
    r"/Users/",
    r"/home/[^/\s]+/",
    r"/root/",
    r"/Volumes/",
    r"/private/(?:var|tmp)/",
    r"/var/folders/",
    r"[A-Za-z]:[\\/]+Users[\\/]",
    r"\bfile:/",
    r"(?<![\w.~])~/",
    r"(?<![\w./-])knowledge/[\w.-]+/",
    r"PaultoDo",
    r"(?<![\w.-])/raw/",
)

URL_RE = re.compile(r"https?://[^\s<>()\[\]\"'`]+")
PRIVATE_URN_RE = re.compile(r"^urn:growth-wiki:private:[a-z0-9][a-z0-9-]*$")
KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:[ ]+(.*))?$")


class FrontmatterError(Exception):
    pass


class Plain(str):
    """未加引號、YAML 會轉成非字串型別的值（日期、數字、布林、null）。"""


def parse_scalar(text, line_no):
    text = text.strip()

    def fail(reason):
        raise FrontmatterError(f"第 {line_no} 行：{reason}")

    if text.startswith('"'):
        if len(text) < 2 or not text.endswith('"'):
            fail("雙引號字串未結束，或引號後還有內容")
        try:
            return json.loads(text)
        except ValueError:
            fail("無法解析的雙引號字串")
    if text.startswith("'"):
        if len(text) < 2 or not text.endswith("'") or "'" in text[1:-1].replace("''", ""):
            fail("無法解析的單引號字串")
        return text[1:-1].replace("''", "'")
    if text == "[]":
        return []
    if text[:1] in "[]{}&*!|>%@`,#" or text.startswith(("- ", "? ", ": ")):
        fail("不支援的 YAML 寫法（flow collection、anchor、tag 等），請改用引號或區塊寫法")
    if ": " in text or text.endswith(":") or " #" in text:
        fail("未加引號的值含 ': ' 或 ' #'，請加引號")
    if re.match(r"^(\d{4}-\d{1,2}-\d{1,2}([Tt ].*)?|[-+]?(\d[\d_]*)(\.\d*)?|true|True|TRUE|false|False|FALSE|null|Null|NULL|~)$", text):
        return Plain(text)
    return text


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def parse_frontmatter(block):
    lines = block.split("\n")
    data = {}
    index = 0

    def blank(line):
        return not line.strip() or line.lstrip().startswith("#")

    def fail(i, reason):
        raise FrontmatterError(f"第 {i + 2} 行：{reason}")

    def put(target, key, value, i):
        if key in target:
            fail(i, f"重複的欄位 {key}")
        target[key] = value

    while index < len(lines):
        line = lines[index]
        if "\t" in line:
            fail(index, "不可使用 tab")
        if blank(line):
            index += 1
            continue
        match = KEY_RE.match(line.rstrip())
        if not match:
            fail(index, "無法解析（頂層必須是 'key: value'）")
        key, raw = match.group(1), (match.group(2) or "").strip()
        key_line = index
        index += 1

        children = []
        while index < len(lines):
            child = lines[index]
            if "\t" in child:
                fail(index, "不可使用 tab")
            if child.strip() and indent_of(child) == 0 and not child.startswith("- "):
                break
            children.append((index, child))
            index += 1

        if raw in (">", ">-", "|", "|-"):
            parts = [text.strip() for _, text in children]
            put(data, key, (" " if raw[0] == ">" else "\n").join(parts).strip(), key_line)
            continue

        children = [(i, text.rstrip()) for i, text in children if not blank(text)]
        if raw:
            if children:
                fail(children[0][0], "不支援跨行的值，請改用 >- 區塊寫法")
            put(data, key, parse_scalar(raw, key_line + 2), key_line)
            continue
        if not children:
            put(data, key, Plain("null"), key_line)
            continue

        base = indent_of(children[0][1])
        if children[0][1].lstrip().startswith("- "):
            items = []
            current = None
            for i, text in children:
                level, body = indent_of(text), text.lstrip()
                if level == base and body.startswith("- "):
                    body = body[2:].strip()
                    pair = KEY_RE.match(body)
                    if pair:
                        current = {}
                        items.append(current)
                        if not pair.group(2):
                            fail(i, "清單項目內不支援巢狀結構")
                        put(current, pair.group(1), parse_scalar(pair.group(2), i + 2), i)
                    else:
                        current = None
                        items.append(parse_scalar(body, i + 2))
                    continue
                pair = KEY_RE.match(body)
                if current is None or level != base + 2 or not pair or not pair.group(2):
                    fail(i, "清單縮排或格式無法解析")
                put(current, pair.group(1), parse_scalar(pair.group(2), i + 2), i)
            put(data, key, items, key_line)
        else:
            mapping = {}
            for i, text in children:
                pair = KEY_RE.match(text.lstrip())
                if indent_of(text) != base or not pair or not pair.group(2):
                    fail(i, "巢狀欄位只支援一層 'key: value'")
                put(mapping, pair.group(1), parse_scalar(pair.group(2), i + 2), i)
            put(data, key, mapping, key_line)
    return data


def is_text(value):
    return isinstance(value, str) and not isinstance(value, Plain) and bool(value.strip())


def is_date(value):
    if not isinstance(value, str) or not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def is_public_url(value):
    if not isinstance(value, str) or not re.match(r"^https?://\S+$", value):
        return False
    try:
        host = (urlsplit(value).hostname or "").lower()
    except ValueError:
        return False
    if "." not in host or host.endswith((".local", ".internal", ".ts.net", ".localhost")):
        return False
    return not re.match(r"^(127\.|10\.|192\.168\.|169\.254\.|0\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)", host)


def strip_code(body):
    """移除 fenced code、HTML 註解與 inline code，避免裡面的標題或連結被當真。"""
    body = re.sub(r"<!--.*?(-->|\Z)", "", body, flags=re.S)
    kept, fence = [], None
    for line in body.split("\n"):
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if fence:
            if marker and marker.group(1).startswith(fence):
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue
        kept.append(line)
    return re.sub(r"`[^`\n]*`", "", "\n".join(kept))


def section_has_content(body, pattern):
    lines = body.split("\n")
    for index, line in enumerate(lines):
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if not heading or not re.search(pattern, heading.group(2)):
            continue
        level = len(heading.group(1))
        for following in lines[index + 1:]:
            other = re.match(r"^(#{1,6})\s", following)
            if other and len(other.group(1)) <= level:
                break
            if not other and following.strip():
                return True
    return False


def check_links(path, body, files, errors):
    targets = [m.group(1) for m in re.finditer(r"\]\(\s*<?([^)\s>]+)>?[^)]*\)", body)]
    targets += [m.group(1) for m in re.finditer(r"^\s{0,3}\[(?!\^)[^\]]+\]:\s*<?([^\s>]+)", body, flags=re.M)]
    for target in targets:
        if re.match(r"^(https?://|mailto:|#)", target):
            continue
        if not target.startswith("/") or target.split("#")[0].lstrip("/") not in files:
            errors.append(f"{path}: 內文連結 '{target}' 無法公開開啟（只接受 http(s)、#錨點，或指向本庫現有頁面的 /目錄/頁面.md）")
    for match in re.finditer(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]", body):
        page = match.group(1).strip().rstrip("\\")
        if f"{page}.md" not in files:
            errors.append(f"{path}: WikiLink [[{page}]] 找不到對應頁面")


def check_sources(path, data, files, errors):
    sources = data.get("sources")
    if sources is None:
        return []
    if not isinstance(sources, list) or not all(isinstance(item, dict) for item in sources):
        errors.append(f"{path}: sources 必須是欄位物件的清單")
        return []
    seen, public = set(), []
    for number, source in enumerate(sources, 1):
        label = f"{path}: sources 第 {number} 筆"
        for field in ("id", "resource", "title", "author"):
            if not is_text(source.get(field)):
                errors.append(f"{label}缺少字串欄位 {field}")
        modified = source.get("last_modified")
        if modified == "unknown":
            if not is_date(source.get("accessed_at")):
                errors.append(f"{label} last_modified 為 unknown 時必須提供 accessed_at（YYYY-MM-DD）")
        elif not is_date(modified):
            errors.append(f"{label} last_modified 必須是 YYYY-MM-DD 或 \"unknown\"")
        identifier = source.get("id")
        if isinstance(identifier, str):
            if identifier in seen:
                errors.append(f"{label} id 重複：{identifier}")
            seen.add(identifier)
        resource = source.get("resource")
        if not is_text(resource):
            continue
        if is_public_url(resource):
            public.append(resource)
        elif PRIVATE_URN_RE.match(resource):
            if source.get("access") != "private":
                errors.append(f"{label}是私有參考，必須標記 access: private")
        elif path == "overview.md" and resource.startswith("/") and resource.lstrip("/") in files:
            public.append(resource)
        else:
            errors.append(f"{label} resource '{resource}' 不是公開 http(s) URL，也不是 urn:growth-wiki:private:<slug>")
    return public


def check_entry(path, text, files, errors):
    match = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, flags=re.S)
    if not match:
        errors.append(f"{path}: 缺少 frontmatter")
        return
    try:
        data = parse_frontmatter(match.group(1))
    except FrontmatterError as error:
        errors.append(f"{path}: frontmatter {error}")
        return
    body = strip_code(text[match.end():])

    for field in ("type", "title"):
        if not is_text(data.get(field)):
            errors.append(f"{path}: 缺少字串欄位 {field}")
    for field in ("description", "resource", "summary"):
        if field in data and not is_text(data[field]):
            errors.append(f"{path}: {field} 必須是字串")
    if "tags" in data and not (isinstance(data["tags"], list) and all(is_text(tag) for tag in data["tags"])):
        errors.append(f"{path}: tags 必須是字串清單")
    if "visibility" in data and data["visibility"] not in ("public", "private"):
        errors.append(f"{path}: visibility 只能是 public 或 private")
    if is_text(data.get("resource")) and not is_public_url(data["resource"]):
        errors.append(f"{path}: resource 必須是公開 http(s) URL")

    status = data.get("status")
    if status not in STATUSES:
        errors.append(f"{path}: status 必須是 {' / '.join(STATUSES)}，目前是 {status!r}")

    page_type = data.get("type")
    if path in NAV_TYPES:
        if page_type != NAV_TYPES[path]:
            errors.append(f"{path}: type 必須是 {NAV_TYPES[path]}")
    elif page_type in NAV_TYPES.values():
        errors.append(f"{path}: type {page_type} 只保留給根目錄導覽／規格頁，不可用來略過證據規則")

    check_links(path, body, files, errors)
    public = check_sources(path, data, files, errors)

    if "stale_after" in data and not (is_text(data["stale_after"]) and is_date(data["stale_after"])):
        errors.append(f"{path}: stale_after 必須是加引號的 \"YYYY-MM-DD\" 有效日期")

    if path in NAV_TYPES:
        # SCHEMA.md 是規格文件（不進公開投影）；overview.md 套用 Overview 例外規則。
        if path == "overview.md" and status == "stable" and not public:
            errors.append(f"{path}: stable 的 Overview 必須有 sources（公開 URL 或本庫現有頁面）")
        return

    time_sensitive = data.get("time_sensitive")
    if time_sensitive is not None and not (isinstance(time_sensitive, Plain) and time_sensitive in ("true", "false")):
        errors.append(f"{path}: time_sensitive 只能是未加引號的 true 或 false")
    opted_out = isinstance(time_sensitive, Plain) and time_sensitive == "false"
    if opted_out and page_type == "Platform Guidance":
        errors.append(f"{path}: Platform Guidance 一律屬時效性條目，不可設 time_sensitive: false")
    if "stale_after" not in data and not opted_out:
        errors.append(f"{path}: 時效性條目缺少 stale_after（非時效性請明寫 time_sensitive: false）")

    if status == "stable":
        if not public:
            errors.append(f"{path}: stable 必須有 sources，且至少一筆是可公開核對的 http(s) URL")
        for name, pattern in REQUIRED_SECTIONS:
            if not section_has_content(body, pattern):
                errors.append(f"{path}: stable 缺少段落「{name}」或段落是空的")
        approver = data.get("approved_by")
        if not (is_text(approver) and re.match(r"^human:[\w.-]+$", approver)):
            errors.append(f"{path}: stable 缺少人類核准紀錄 approved_by: \"human:<id>\"")
        if not is_date(data.get("approved_at")):
            errors.append(f"{path}: stable 缺少核准日期 approved_at（YYYY-MM-DD）")


def list_files(root):
    found = []
    for current, directories, names in os.walk(root):
        links = [name for name in directories if os.path.islink(os.path.join(current, name))]
        directories[:] = sorted(name for name in directories if name not in SKIP_NAMES and name not in links)
        for name in names + links:
            if name not in SKIP_NAMES:
                found.append(os.path.relpath(os.path.join(current, name), root).replace(os.sep, "/"))
    return sorted(found)


def run(root):
    errors, entries = [], []
    files = list_files(root)
    known = set(files)
    for path in files:
        parts = path.split("/")
        full = os.path.join(root, path)
        if os.path.islink(full):
            errors.append(f"{path}: 不接受符號連結")
            continue
        if any(part.lower() == "candidates" for part in parts[:-1]):
            errors.append(f"{path}: 拒收 candidates/** 衝突殘留檔")
            continue
        if parts[0] == ".github":
            continue
        if len(parts) == 1:
            if path not in ROOT_FILES:
                errors.append(f"{path}: 不在根目錄白名單")
                continue
        elif parts[0] not in CONTENT_DIRS:
            errors.append(f"{path}: 目錄 {parts[0]}/ 不在白名單（{', '.join(CONTENT_DIRS)}）")
            continue
        elif any(part.lower() == "raw" for part in parts[:-1]):
            errors.append(f"{path}: 不接受 raw/ 目錄")
            continue
        elif not path.endswith(".md"):
            errors.append(f"{path}: 內容目錄只接受 .md")
            continue

        try:
            with open(full, encoding="utf-8") as handle:
                text = handle.read().lstrip("﻿").replace("\r\n", "\n")
        except UnicodeDecodeError:
            errors.append(f"{path}: 不是 UTF-8 文字檔")
            continue

        scanned = URL_RE.sub("URL", text)
        for number, line in enumerate(scanned.split("\n"), 1):
            for pattern in LOCAL_PATH_PATTERNS:
                found = re.search(pattern, line)
                if found:
                    errors.append(f"{path}:{number}: 含本機／私有路徑 '{found.group(0)}'")
                    break

        if len(parts) > 1 or path in ROOT_ENTRIES:
            entries.append(path)
            check_entry(path, text, known, errors)
    return entries, errors


def main():
    parser = argparse.ArgumentParser(description="growth-wiki-hitl PR Gate")
    default_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--root", default=default_root, help="要檢查的 repo 目錄")
    root = os.path.abspath(parser.parse_args().root)
    if not os.path.isfile(os.path.join(root, "overview.md")):
        print(f"PR Gate FAIL: {root} 沒有 overview.md")
        return 1
    entries, errors = run(root)
    for path in entries:
        print(f"checked {path}")
    if errors:
        print(f"\nPR Gate FAIL（{len(errors)} 項）：")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"\nPR Gate PASS：{len(entries)} 個條目")
    return 0


if __name__ == "__main__":
    sys.exit(main())
