# Azure DevOps — write recipes

Mutating calls. **Delivery only.** Values, auth, scopes: `config.md` (run its setup block; verify auth and identity first). Reads: `read.md`. PR drafting and review-reply rules: skill `git-workflow`.

## Rules

- **Published under the operator's name** — everything below appears as the PAT owner, not as an AI.
- **Gated.** Post only the **exact approved text** to the **exact target** (PR id, thread id) given in the spawn prompt. No text/target in the prompt → exit and ask the parent; don't draft-and-post.
- **Never resolve threads** — no `PATCH` of thread `status`. Resolution is the reviewer's/operator's call. Reply only.
- **Never push.** Creating a PR assumes the source branch is already pushed (otherwise the call fails confusingly).
- **Reply, don't fix** — a reply that promises a change doesn't make it.
- Show the response body on failure. Common causes: source branch not pushed, wrong repo name, PAT missing `vso.code_write` (401).

Recipes are `[VERIFIED]` or `[DOCS-DERIVED]`/`UNVERIFIED`.

## W1. Create a PR `[VERIFIED for base fields]`
Scope `vso.code_write`.
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" -X POST \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests?api-version=7.1" \
  -H "Content-Type: application/json" \
  -d '{ "sourceRefName": "refs/heads/<branch>", "targetRefName": "refs/heads/<target>",
        "title": "...", "description": "...", "isDraft": false }'
```
- `[DOCS-DERIVED]` extras: `"workItemRefs": [{"id": "12345"}]`, `"isDraft": true`.
- **Reviewers: omit.** `"reviewers": [{"id": "<identity-guid>"}]` needs GUIDs, which the PAT can't resolve (`config.md` → Limitations). If reviewers were requested, create without them and **report that plainly**.
- Report: title, `https://dev.azure.com/{org}/{project}/_git/{repo}/pullrequest/{id}`, `pullRequestId`.

## W2. Reply to a thread `[VERIFIED]`
Not `/threads` (that creates an orphan new thread). `parentCommentId` = `id` of the comment answered; the opening comment is `1`.
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" -X POST \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR/threads/$THREAD/comments?api-version=7.1" \
  -H "Content-Type: application/json" \
  -d '{ "parentCommentId": 1, "content": "...", "commentType": "text" }'
```
One POST per approved reply. Report thread, reply, new comment id; list skipped threads.

## W3. New thread `[VERIFIED]`
Only when the spawn prompt asks for a new comment. Omit `threadContext` for a PR-level comment.
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" -X POST \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR/threads?api-version=7.1" \
  -H "Content-Type: application/json" \
  -d '{ "comments": [ { "parentCommentId": 0, "content": "...", "commentType": "text" } ],
        "status": "active",
        "threadContext": { "filePath": "/src/File.cs",
          "rightFileStart": { "line": 2, "offset": 1 }, "rightFileEnd": { "line": 2, "offset": 6 } } }'
```

## W4. Attachments (screenshots in PR descriptions) — UNVERIFIED — confirm in smoke test
Written from docs, never executed. PR descriptions render attachments inline. Upload, then reference the returned URL in the description as `![alt](<url>)`.
```bash
# PR attachment (scope vso.code_write) — preferred
curl -s -u ":$AZURE_DEVOPS_PAT" -X POST \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullRequests/$PR/attachments/<file-name>.png?api-version=7.1" \
  -H "Content-Type: application/octet-stream" --data-binary @<file>.png
# fallback: work-item attachments endpoint
#   POST https://dev.azure.com/$ORG/$PROJ/_apis/wit/attachments?fileName=<file-name>.png&api-version=7.1
```
Response carries `url`. A PR attachment needs the PR to exist first (create, upload, then update the description via W5). If the call fails, report the response and leave the screenshot out; don't invent a URL.

## W5. Update a PR description `[DOCS-DERIVED]`
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" -X PATCH \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR?api-version=7.1" \
  -H "Content-Type: application/json" -d '{ "description": "..." }'
```
Description cap: 4000 characters.

## W6. Re-queue a build `[DOCS-DERIVED]`
Scope `vso.build_execute` (untested on the held PAT — a 401 means the scope is missing). Only when explicitly instructed.
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" -X POST \
  "https://dev.azure.com/$ORG/$PROJ/_apis/build/builds?api-version=7.1" \
  -H "Content-Type: application/json" \
  -d '{ "definition": { "id": <definitionId> }, "sourceBranch": "refs/heads/<branch>" }'
```
Definition id: `definition.id` from a build in `read.md` D10/D11.
