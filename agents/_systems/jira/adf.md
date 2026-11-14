# Jira — ADF notes for the converter

Rich text in REST v3 (`description`, `comment.body`) is ADF JSON; Markdown strings 400 with `INVALID_INPUT`. **Never hand-assemble ADF**: pipe the approved Markdown through `md2adf.py` (`write.md`). Reading ADF: `read.md`.

Envelope: `{"type":"doc","version":1,"content":[…blocks]}` — `version` is always `1` and required.

## What md2adf.py emits
| Markdown | ADF |
|---|---|
| `# … ######` | `heading` + `attrs.level` |
| paragraph; line break inside it | `paragraph`; `hardBreak` |
| `- ` / `* ` list; `1. ` list (flat) | `bulletList` / `orderedList`, each item `listItem` → `paragraph` |
| `---` `***` `___` (spaces between allowed: `* * *`) | `rule` |
| fenced block | `codeBlock` (+ `attrs.language`) |
| `**b**` `*i*` `_i_` `` `c` `` `[t](url)` | text marks `strong` `em` `code` `link` |

Link URLs may contain balanced parentheses (`[a](https://x/a_(b))`); an unclosed, empty or whitespace-containing URL (`[x](a b)`) is rejected like unsupported syntax.

Passed through literally (no conversion, no error): `~~strike~~`, `<br>` and inline HTML, `[ ]`/`[x]` task markers. A backslash before one of `` \ ` * _ [ ] ( ) # `` is removed and the character kept (`\*` → `*`); any other backslash stays. Regression checks: `bash agents/_systems/jira/fixtures/check.sh`.

Unsupported (tables, blockquotes, images, nested lists, raw HTML) → exit 1, stderr message, no stdout. Report that to the parent; do not strip or rewrite the text to make it pass.

## Server gotchas (verified against MS-6548)
- `listItem` content must be block nodes (paragraph), never bare text.
- No empty paragraph: `"content":[]` and an omitted `content` both 400 — the converter never emits one; blank lines only separate blocks.
- `\n` inside a text node is accepted but renders as whitespace — hence `hardBreak`.
- `inlineCard` (issue mention) is inline-only and must sit inside a paragraph; the converter does not emit it (a bare `MS-123` stays text).
- A 400 from `/issue` names the field, not the node. Bisect by posting one block at a time as a comment on a scratch issue; `DELETE $B/issue/KEY/comment/ID` cleans up (204).
