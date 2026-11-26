# Publish handoff

Read before every Publish spawn. Publish checks the prompt line by line against its gate; anything not in this shape is refused and costs a re-spawn.

## The block

```
user approved: <action> <target>
user approved: <action> <target>
...

--- text: <target> ---
<exact approved text, inline>
--- end ---

Files:
- <absolute path>   (attachments only)

Context: <org/project/repo, ids, anything else Publish needs>
```

## Approval lines

- **One line per action × target.** Two PRs, three issues or a story plus its link → one line each. A line covering several targets ("update three issues as below") is refused.
- **The line itself names the target**: `open PR feature/x → main`, `transition MS-1234 → Up next`, `post replies on PR 125702`. Target only in `Context` → refused.
- **Every side effect gets its own line**, wherever it is mentioned: issue links, transitions, retargets, title changes, flag targeting per environment. Sweep the whole prompt before spawning: each verb that writes has a matching `user approved:` line.
- **Attachments ride on the text's approval**: images the approved body references, passed under `Files`, need no separate upload line (Publish uploads them and swaps in the URLs).
- Ungated actions (flag create, build re-queue) need no approval line, but name them explicitly.

## Text

- Inline, between the markers, byte for byte what the user approved. A file path in place of the text is refused.
- No local references (`/tmp/`, `/Users/`, `~/`, `file://`, `localhost`) in the text; screenshot references point to files under `Files`.
- Approval lines and `Context` never carry text Publish should post; only the text blocks do.

Done when every write named anywhere in the prompt has its own `user approved:` line naming its target, and every posted text is inline.
