# LaunchDarkly — config

Project, ids, environments, auth and policy. Recipes: `read.md` (GET only), `write.md` (mutating; Publish/Verify only).

| Setting | Value |
|---|---|
| Project key | `after-purchase` (171 flags) |
| API base | `https://app.launchdarkly.com/api/v2` |
| Token env var | `LAUNCHDARKLY_PAT` |
| Keychain items | token: `orca-launchdarkly-token`; dev environment key: `launchdarkly-dev-env` (→ `$LD_DEV_ENV`) |
| Token identity | a **service token**, not a user token — writes are attributed to the token, not a person. Confirm with `/caller-identity` (`read.md`) |
| Critical environments | `production` only (`critical=true`); all others `false` |
| MCP server | **removed on purpose — do not re-add** (see below) |

Auth: the refill pattern is in `~/.agents/agents/_systems/_auth.md`. Setup for every call:

```bash
. ~/.config/secrets/secret-env.sh && secret_env LAUNCHDARKLY_PAT LD_DEV_ENV
: "${LD_DEV_ENV:?not set — see Environments}"
LD="https://app.launchdarkly.com/api/v2"
PROJ="after-purchase"
AUTH=(-H "Authorization: $LAUNCHDARKLY_PAT")   # plain token, no "Bearer" prefix
```

`Bearer api-xxxx…` fails; the header is `Authorization: api-xxxx…` verbatim.

## Environments

The four ever touched:

| Key | Use |
|---|---|
| `$LD_DEV_ENV` | the operator's own development environment ("dev" always means this). Its key contains the operator's name, so it is not written down; it comes from the keychain item above |
| `ci` | shared CI |
| `uat` | shared UAT |
| `production` | live customers, the only `critical=true` environment |

The project has 17 environments; the other 13 are **other developers' personal environments**. They are read-only property of their owner: no enable, disable or tidy-up. A task that seems to need one → stop and report.

## Policy

- Writes go to `$LD_DEV_ENV`, `ci`, `uat`, `production` and nowhere else. Flipping a flag in someone else's environment changes their local behaviour with no warning.
- Rollout order is fixed: `$LD_DEV_ENV` → `ci` → `uat` → `production`, verified at each step, one environment per request (no batching into one blind loop).
- Flags change running production behaviour: no dry-run, no undo; a `turnFlagOn` on `production` reaches customers within seconds. Treat every write as a deploy.
- Before any POST/PATCH/DELETE on a gated action (see `write.md`), show flag key **and** name (the key is an opaque UUID), every environment key touched, and the exact instruction; then wait for approval. Reads need none.
- Verify auth (`/caller-identity`) before the first write; `tokenName` says whose writes these are.

| Auth response | Meaning | Action |
|---|---|---|
| `200` + `tokenName`, `accountId` | valid | proceed |
| `401 {"code":"unauthorized","message":"Invalid key"}` | token dead, revoked or absent | stop, report: operator must rotate |
| `Invalid account ID header` | **no credential was sent** — not a bad token, wrong account or header problem | fix the caller (refill the var) |

## MCP server removed — do not re-add

`@launchdarkly/mcp-server` was removed from pi and Claude Code. It reads its credential **only** from the `--api-key` argument; given `LD_ACCESS_TOKEN` it starts, runs unauthenticated and answers every call with `Invalid account ID header` (cost an afternoon chasing token/account/header theories). It also cost 20 tool definitions of context per conversation, had no semantic-patch targeting, and duplicated the token into two config files that drifted. REST covers strictly more. Raw REST with a token is the only path; there is no fallback.
