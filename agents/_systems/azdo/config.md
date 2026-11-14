# Azure DevOps — config

Org, project, auth. Recipes: `read.md` (GET only; Research, Debug), `write.md` (mutating; Delivery only). PR/review workflow and etiquette: skill `git-workflow`.

| Setting | Value |
|---|---|
| Organisation | `collectorbank` |
| Default project | `Teamy McTeamface` — `Teamy%20McTeamface` in URL paths; GUID `2cca68fc-4c5c-42c2-bb57-2a45f031ea75` |
| Auth | HTTP basic, empty username, PAT as password: `curl -s -u ":$AZURE_DEVOPS_PAT"` |
| PAT env var | `AZURE_DEVOPS_PAT` (`ORCA_AZURE_DEVOPS_TOKEN` holds the same value) |
| PAT keychain item | `orca-azure-devops-pat` |
| PAT scopes held | observed: Code (read/write), Build (read). Identity/Graph read: **no**. Build execute, Profile: untested — discover by use |
| MCP server | configured but not connected — **unavailable**, don't use |
| `az` CLI | extension installed but **not activated** — don't attempt |
| Branch convention | `{type}/{TicketNo}_{short-description}`, type ∈ `feature` \| `task` \| `bug` |
| PR title format | `Short description [TicketNo]` |

Auth refill: `~/.agents/agents/_systems/_auth.md`. Setup for every call:

```bash
. ~/.config/secrets/secret-env.sh && secret_env AZURE_DEVOPS_PAT
ORG="collectorbank"
PROJ="Teamy%20McTeamface"
PROJID="2cca68fc-4c5c-42c2-bb57-2a45f031ea75"
REPO="<repo-name>"          # from git remote get-url origin
```

Remote shape: `https://<user>@dev.azure.com/<org>/<project%20encoded>/_git/<repo>`; a PR web URL adds `/pullrequest/{id}`.

## Auth state table

Verify auth before the first write. First byte of the body, not the status code alone:

```bash
curl -s -u ":$AZURE_DEVOPS_PAT" "https://dev.azure.com/$ORG/_apis/projects?api-version=7.1" | head -c 1
```

| Response | Meaning | Action |
|---|---|---|
| `200` + body starting `{` or `[` | PAT valid, scope sufficient | proceed |
| `401`, empty body | PAT valid, **scope missing** for this endpoint | name the scope, don't retry |
| `302` → sign-in, or `203` + HTML body (first byte `<`) | PAT invalid or expired | stop; tell the operator to regenerate |

On `401` give one actionable line: `401 on <endpoint> — the PAT is missing <scope>. Add it at https://dev.azure.com/<org>/_usersSettings/tokens (edit, tick scope, regenerate, re-export). Without it, <capability> is unavailable.` Don't work around it or quietly skip the feature.

| Capability | Scope |
|---|---|
| Read PRs, threads, diffs, statuses | Code (read) `vso.code` |
| Post comments, create/abandon PRs | Code (write) `vso.code_write` |
| Read builds, timeline, logs | Build (read) `vso.build` |
| Queue builds | Build (execute) `vso.build_execute` |
| Resolve reviewer emails → GUIDs | Identity (read) `vso.identity` / Graph `vso.graph` |
| `connectionData` identity check | Profile (read) `vso.profile` |

Identity check (shows whose name a write will appear under; note `-preview`):

```bash
curl -s -u ":$AZURE_DEVOPS_PAT" "https://dev.azure.com/$ORG/_apis/connectionData?api-version=7.1-preview" \
  | jq -r '.authenticatedUser.properties.Account."$value"'
```

## Limitations

- **No reviewers on PR create.** Reviewers need identity GUIDs; resolving them needs Identity read, which the PAT lacks (`vssps.dev.azure.com/$ORG/_apis/identities` → 401). Create the PR without reviewers and **report that** so they can be added in the web UI. Fix is operator-side: add Identity read to the PAT. Mention once.

## Gotchas

- Empty `$AZURE_DEVOPS_PAT` is launch order, not a missing token — refill first.
- Invalid PAT returns 302/HTML, not 401.
- `api-version=7.1` is not universal: `policy/evaluations` and `connectionData` need `7.1-preview` (plain `7.1` → 400 `VssInvalidPreviewVersionException`; the body names the version).
- `Content-Type: application/json` is required on every POST/PATCH body.
- Three distinct comment endpoints (new thread / reply / status) — see `write.md`.
- System/bot threads look like human threads — filter in `read.md`.
- Build logs are plain text, not JSON. Timeline `issues[].message` usually already has the error.
- `changeType: "delete"` entries can have `path: null`.
- `az repos pr policy list` ignores `AZURE_DEVOPS_EXT_PAT`; `az pipelines build list` has no repo filter (moot while `az` is off).
