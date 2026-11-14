#!/usr/bin/env python3
"""Markdown -> Atlassian Document Format (ADF), stdin -> stdout. Python 3 stdlib only.

Usage: md2adf.py < in.md > out.json

Supported: # headings (1-6), paragraphs (a line break inside a paragraph becomes
hardBreak), - / * bullet lists, 1. numbered lists (flat), --- rule, fenced code
blocks, **bold**, *italic* / _italic_, `inline code`, [text](url).
Text is copied verbatim: no reflow, no smart quotes. `- [ ] x` keeps "[ ] x" as text.

Anything else (tables, blockquotes, images, nested lists, indented continuation,
raw HTML blocks) exits 1 with a message on stderr and nothing on stdout, so text is
never silently dropped.
"""
import json
import re
import sys


class Unsupported(Exception):
    pass


BULLET = re.compile(r"^([-*])\s+(.*)$")
ORDERED = re.compile(r"^\d+[.)]\s+(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^```\s*([\w+#.-]*)\s*$")
RULE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")


def text(s, marks):
    node = {"type": "text", "text": s}
    if marks:
        node["marks"] = list(marks)
    return node


def inline(s, marks=()):
    """Parse inline Markdown into ADF text nodes."""
    out = []
    buf = []
    i = 0
    n = len(s)

    def flush():
        if buf:
            out.append(text("".join(buf), marks))
            buf.clear()

    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n and s[i + 1] in "\\`*_[]()#":
            buf.append(s[i + 1])
            i += 2
            continue
        if c == "`":
            j = s.find("`", i + 1)
            if j > i + 1:
                flush()
                out.append(text(s[i + 1:j], list(marks) + [{"type": "code"}]))
                i = j + 1
                continue
        if s.startswith("**", i):
            j = s.find("**", i + 2)
            if j > i + 2:
                flush()
                out.extend(inline(s[i + 2:j], list(marks) + [{"type": "strong"}]))
                i = j + 2
                continue
        if c in "*_" and not s.startswith(c * 2, i):
            prev_ok = i == 0 or not (s[i - 1].isalnum())
            j = s.find(c, i + 1)
            while j != -1 and j + 1 < n and s[j + 1] == c:
                j = s.find(c, j + 2)
            if j > i + 1 and prev_ok and not s[i + 1].isspace() and (
                c == "*" or j + 1 == n or not s[j + 1].isalnum()
            ):
                flush()
                out.extend(inline(s[i + 1:j], list(marks) + [{"type": "em"}]))
                i = j + 1
                continue
        if c == "!" and s.startswith("![", i):
            raise Unsupported("images are not supported")
        if c == "[":
            m = re.match(r"\[([^\]]+)\]\(", s[i:])
            if m:
                start = i + m.end()
                depth, j = 1, start
                while j < n and depth:
                    if s[j] == "(":
                        depth += 1
                    elif s[j] == ")":
                        depth -= 1
                    j += 1
                if depth:
                    raise Unsupported(f"unclosed link URL in: {s[i:]!r}")
                url = s[start:j - 1]
                if not url or re.search(r"\s", url):
                    raise Unsupported(f"link URL empty or contains whitespace: {s[i:j]!r}")
                flush()
                link = {"type": "link", "attrs": {"href": url}}
                out.extend(inline(m.group(1), list(marks) + [link]))
                i = j
                continue
        buf.append(c)
        i += 1
    flush()
    return out


def paragraph(lines):
    content = []
    for k, line in enumerate(lines):
        if k:
            content.append({"type": "hardBreak"})
        content.extend(inline(line))
    return {"type": "paragraph", "content": content}


def convert(src):
    lines = src.replace("\r\n", "\n").split("\n")
    blocks = []
    para = []
    i = 0

    def end_para():
        if para:
            blocks.append(paragraph(para))
            para.clear()

    while i < len(lines):
        line = lines[i]
        ln = i + 1
        if not line.strip():
            end_para()
            i += 1
            continue
        m = FENCE.match(line)
        if m:
            end_para()
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            if i >= len(lines):
                raise Unsupported(f"line {ln}: unclosed code fence")
            node = {"type": "codeBlock"}
            if m.group(1):
                node["attrs"] = {"language": m.group(1)}
            if any(body):
                node["content"] = [{"type": "text", "text": "\n".join(body)}]
            blocks.append(node)
            i += 1
            continue
        if line.startswith("|"):
            raise Unsupported(f"line {ln}: tables are not supported")
        if line.startswith(">"):
            raise Unsupported(f"line {ln}: blockquotes are not supported")
        if re.match(r"^\s*<[A-Za-z/!]", line):
            raise Unsupported(f"line {ln}: raw HTML is not supported")
        if line[0] in " \t" and (BULLET.match(line.lstrip()) or ORDERED.match(line.lstrip())):
            raise Unsupported(f"line {ln}: nested lists are not supported")
        if RULE.match(line):
            end_para()
            blocks.append({"type": "rule"})
            i += 1
            continue
        m = HEADING.match(line)
        if m:
            end_para()
            blocks.append({
                "type": "heading",
                "attrs": {"level": len(m.group(1))},
                "content": inline(m.group(2)),
            })
            i += 1
            continue
        bm, om = BULLET.match(line), ORDERED.match(line)
        if bm or om:
            end_para()
            kind, rx = ("bulletList", BULLET) if bm else ("orderedList", ORDERED)
            items = []
            while i < len(lines) and lines[i].strip():
                cur = lines[i]
                m2 = rx.match(cur)
                if not m2:
                    if cur[0] in " \t":
                        raise Unsupported(f"line {i + 1}: nested/continuation list lines are not supported")
                    if BULLET.match(cur) or ORDERED.match(cur):
                        break  # a different list type starts a new list
                    break
                items.append({
                    "type": "listItem",
                    "content": [{"type": "paragraph", "content": inline(m2.group(m2.lastindex))}],
                })
                i += 1
            blocks.append({"type": kind, "content": items})
            continue
        para.append(line)
        i += 1
    end_para()
    return {"type": "doc", "version": 1, "content": blocks}


def main():
    try:
        doc = convert(sys.stdin.read())
    except Unsupported as e:
        sys.stderr.write(f"md2adf: {e}\n")
        return 1
    sys.stdout.write(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
