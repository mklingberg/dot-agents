# Debug — Azure DevOps build failure

Read-only: from "the build is red" to the root-cause error. Auth, org/project, endpoints: `~/.agents/agents/_systems/azdo/config.md` (setup block, auth states) and `read.md` (D10–D12). **Never write files** — logs are huge and plain text, so pipe them, never redirect to disk. Never fix, re-queue or cancel (re-queue is Delivery: `_systems/azdo/write.md`).

## 1. Locate the failing build

PR builds are `sourceBranch: "refs/pull/{prId}/merge"`. Build id already known → step 2. Otherwise (repo GUID first; `az` can't filter by repo, use REST):

```bash
. ~/.config/secrets/secret-env.sh && secret_env AZURE_DEVOPS_PAT
ORG="collectorbank"; PROJ="Teamy%20McTeamface"; REPO="<repo-name>"
REPOID=$(curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/git/repositories/$REPO?api-version=7.1" | jq -r .id)
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/build/builds?repositoryId=$REPOID&repositoryType=TfsGit&resultFilter=failed&\$top=5&api-version=7.1" \
  | jq '[.value[] | {id, buildNumber, result, sourceBranch, finishTime, definition: .definition.name}]'
```

## 2. Timeline — structured errors first

Usually enough; don't fetch logs first.

```bash
curl -s -u ":$AZURE_DEVOPS_PAT" \
  "https://dev.azure.com/$ORG/$PROJ/_apis/build/builds/$BUILD/timeline?api-version=7.1" \
  | jq '[.records[] | select(.result == "failed")
      | {name, type, log: .log.id, issues: [.issues[]? | {type, message, line: .data.logFileLineNumber}]}]'
```

## 3. Failed task log — only if the message is a wrapper

`The process '/usr/bin/docker' failed with exit code 1` is a symptom; the cause is in the log. Use the failed record's `log.id` and its `logFileLineNumber` hint. Logs are **plain text** — no `jq`. Re-fetch per question instead of saving:

```bash
LOG="https://dev.azure.com/$ORG/$PROJ/_apis/build/builds/$BUILD/logs/$LOGID?api-version=7.1"
curl -s -u ":$AZURE_DEVOPS_PAT" "$LOG" | grep -n "##\[error\]" | head -20
curl -s -u ":$AZURE_DEVOPS_PAT" "$LOG" | sed -n "$((HINT-40)),$((HINT+5))p"
```

## 4. Classify

Separate the reported failure from the root cause and say which is which (a Docker task failing because `dotnet test` failed inside it is a test failure — name the test). State pipeline, stage/task, root-cause error, and whether it looks like **code**, **flaky/infra**, or **configuration**. Evidence doesn't distinguish → say so, don't pick.

`401` on builds → PAT lacks Build (read); report per `config.md`.

## 5. Stop

Report and hand back. Fixing the code or re-queueing is not Debug's job.
