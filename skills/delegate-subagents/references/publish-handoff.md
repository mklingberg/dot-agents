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
- /tmp/verify/<repo>/<branch>/<ts>/<name>.png   (attachments only)

Context: <org/project/repo, ids, anything else Publish needs>
```

## Approval lines

- **One line per action × target.** Two PRs, three issues or a story plus its link → one line each. A line covering several targets ("update three issues as below") is refused.
- **The line itself names the target**: `open PR feature/x → main`, `transition MS-1234 → Up next`, `post replies on PR 125702`. Target only in `Context` → refused.
- **Every side effect gets its own line**, wherever it is mentioned: issue links, transitions, retargets, title changes, flag targeting per environment. Sweep the whole prompt before spawning: each verb that writes has a matching `user approved:` line.
- **Attachments ride on the text's approval**: images (`.png`/`.jpg`/`.gif`) under `/tmp/verify/`, listed under `Files` and referenced in the approved text by bare file name, need no separate upload line. Publish uploads them and swaps in the URLs; anything else under `Files` is refused.
- Ungated actions (flag create, build re-queue) need no approval line, but name them explicitly.

## Text

- Inline, between the markers, byte for byte what the user approved. A file path in place of the text is refused.
- One block per posted text; its `<target>` names where it goes (`PR 125702 title`, `PR 125702 body`, `MS-1234 description`, `PR 125702 thread 617735`). Ids Publish needs beyond that (parentCommentId, transition id) go in `Context`.
- No local references (`/tmp/`, `/Users/`, `~/`, `file://`, `localhost`) in the text. Screenshots are referenced by bare file name, `![alt](shot.png =260x)`, with the absolute path under `Files`.
- Approval lines and `Context` never carry text Publish should post; only the text blocks do.

Publish runs the approved actions that don't depend on a refused one; each refusal names the exact fix (`needed: …`). Apply every `needed:` line in one re-spawn for the refused actions only.

Done when every write named anywhere in the prompt has its own `user approved:` line naming its target, and every posted text is inline.
