# Azure DevOps — read recipes

GET only (Research, Debug). Values, auth, scopes, limitations: `config.md` — run its setup block first. Mutating calls: `write.md`.

Recipes are `[VERIFIED]` (run against the live org) or `[DOCS-DERIVED]`. Example ids and names are real captures kept as evidence.

Base: `https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/...?api-version=7.1`. The repo segment accepts a name or GUID; the project segment still needs encoding.

## 0. Project GUID `[VERIFIED]`

Several endpoints need it; resolve once:
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" "https://dev.azure.com/$ORG/_apis/projects?api-version=7.1" \
  | jq -r '.value[] | "\(.id)  \(.name)"'
```

---

## A. Pull requests — read

### A1. List active PRs `[VERIFIED]`
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests?searchCriteria.status=active&api-version=7.1"
```
```json
{ "count": 1, "value": [ { "pullRequestId": 110274, "status": "active", "title": "..." } ] }
```
`searchCriteria.status`: `active` | `completed` | `abandoned` | `all`. `$top=N` pages.

### A2. Get one PR `[VERIFIED]`
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR?api-version=7.1"
```
```json
{ "pullRequestId": 110274, "status": "active", "title": "...",
  "sourceRefName": "refs/heads/task/ms6446-dry", "targetRefName": "refs/heads/master",
  "isDraft": false, "mergeStatus": "succeeded",
  "reviewers": [ { "displayName": "...", "vote": 0, "isRequired": true } ] }
```
`vote`: `10` approved · `5` approved w/ suggestions · `0` none · `-5` waiting for author · `-10` rejected.

### A3. Changed files `[VERIFIED]`
Two steps — iterations, then that iteration's changes.
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR/iterations?api-version=7.1"

curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR/iterations/$LAST_IT/changes?api-version=7.1"
```
```json
{ "changeEntries": [ { "path": "/src/.../PaymentService.cs", "changeType": "edit" } ] }
```
`changeType: "delete"` entries can carry `path: null` — check `changeType` first.
For line-level diffs, use a local `git diff`; it is cheaper and clearer.

### A4. Policy evaluations and checks `[VERIFIED]`
Needs the **project GUID** in both the path and the `artifactId`, and `7.1-preview`:
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJID/_apis/policy/evaluations?artifactId=vstfs%3A%2F%2F%2FCodeReview%2FCodeReviewId%2F$PROJID%2F$PR&api-version=7.1-preview"
```
```json
[ { "configId": 1272, "type": "Minimum number of reviewers", "status": "queued" },
  { "configId": 1275, "type": "Build", "status": "approved" } ]
```
Plain `api-version=7.1` → HTTP 400 `VssInvalidPreviewVersionException`.

Bot/check statuses (e.g. code coverage) are a separate endpoint:
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR/statuses?api-version=7.1"
```

---

---

## B. Pull request comments (read)

### B5. List threads (raw) `[VERIFIED]`
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR/threads?api-version=7.1"
```
Human thread:
```json
{ "id": 617735, "status": "active", "threadContext": null,
  "comments": [ { "id": 1, "parentCommentId": 0, "commentType": "text",
                  "author": { "displayName": "<name>" },
                  "content": "Behålla som standard? ..." } ] }
```
System thread:
```json
{ "id": 729681, "status": null,
  "comments": [ { "commentType": "system",
                  "author": { "displayName": "Microsoft.VisualStudio.Services.TFS" },
                  "content": "The reference refs/heads/... was updated." } ] }
```
- Human vs system: `comments[0].commentType` is `"text"` vs `"system"` — but NOT reliably:
  the diff-coverage bot posts `"text"`. Also filter on author. Service authors
  include `Microsoft.VisualStudio.Services.TFS`, `Azure Pipelines Test Service`.
- Thread `status`: `active` | `fixed` | `wontFix` | `closed` | `pending` | `unknown`.
  System threads commonly have `status: null` — do not filter on status alone.
- `threadContext` is `null` for general PR comments, populated for file/line comments
  with `filePath` and `rightFileStart`/`rightFileEnd` (or `leftFile*` for the old side).

### B5a. Threads for Research — fixed output shape `[VERIFIED]`
Use this form for PR comment research. Both filters are required: `commentType != "system"` drops branch-updated/policy notices; the author check drops bots posting as ordinary text (the diff-coverage bot posts `commentType: "text"`, author `Azure Pipelines Test Service`). Settled threads (`fixed`, `wontFix`, `closed`) are dropped; nothing left → say so, don't manufacture work.
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO/pullrequests/$PR/threads?api-version=7.1" \
  | jq '[.value[]
      | select(.comments[0].commentType != "system")
      | select(.comments[0].author.displayName
               | test("Azure Pipelines|Microsoft\\.VisualStudio|Test Service|\\[.*\\]\\\\") | not)
      | select(.status == "active" or .status == "pending")
      | {id, status,
         file: .threadContext.filePath,
         line: .threadContext.rightFileStart.line,
         comments: [.comments[] | {id, parentCommentId, author: .author.displayName, content}]}]'
```
Report per thread: thread id, status, file path + line, and per comment: id, parentCommentId, author, verbatim content. For file threads, quote the code at that line on the PR source branch.

---

## D. Builds

### D10. Recent builds for a repo `[VERIFIED]`
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/build/builds?repositoryId=$REPOID&repositoryType=TfsGit&\$top=10&api-version=7.1"
```
```json
{ "value": [ { "id": 873400, "buildNumber": "20260701.1", "status": "completed",
               "result": "succeeded", "sourceBranch": "refs/pull/110274/merge" } ] }
```
`resultFilter=failed|succeeded|canceled|partiallySucceeded`. PR builds use
`refs/pull/{prId}/merge`. `az pipelines build list` has no repo filter — REST only.

### D11. One build `[VERIFIED]`
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/build/builds/$BUILD?api-version=7.1"
```
```json
{ "id": 890833, "status": "completed", "result": "failed",
  "definition": { "name": "<pipeline-name>" },
  "sourceBranch": "refs/pull/112534/merge", "reason": "pullRequest" }
```

### D12. Failure → error text `[VERIFIED]`
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/build/builds/$BUILD/timeline?api-version=7.1"
```
```json
{ "id": "bce25633-...", "name": "Docker", "type": "Task", "log": 8, "errorCount": 1,
  "issues": [ { "type": "error",
                "message": "The process '/usr/bin/docker' failed with exit code 1",
                "data": { "logFileLineNumber": "509" } } ] }
```
Then, only if the message is a wrapper, fetch that record's log (**plain text**):
```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/build/builds/$BUILD/logs/8?api-version=7.1"
```
Real example: the Docker task error above was a symptom; the log line ~509 showed
`process "/bin/sh -c dotnet test ./MyWalley.sln --no-restore" did not complete successfully`
— a failing test suite, not a Docker problem.

---

## Paging and limits

`$top`/`$skip` sufficed on every endpoint tested. Larger result sets may return an `x-ms-continuationtoken` header — not observed; don't assume its absence generalises. Responses carry `X-RateLimit-Cost`; no throttling was hit.
