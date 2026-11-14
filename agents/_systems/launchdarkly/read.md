# LaunchDarkly — read recipes (GET only)

Setup (`$LD`, `$PROJ`, `$AUTH`, auth refill) is in `config.md`. Everything here is read-only and needs no approval. Verified against `after-purchase`.

## Who am I
```bash
curl -s "${AUTH[@]}" "$LD/caller-identity"
```
```json
{"accountId":"57daae…","authKind":"token","tokenKind":"auth","tokenName":"<service token name>","serviceToken":true}
```
`tokenName` is what appears against every write.

## List environments
```bash
curl -s "${AUTH[@]}" "$LD/projects/$PROJ/environments?limit=25" \
  | jq -r '.items[] | "\(.key)\t\(.name)\tcritical=\(.critical)"'
```
17 items. Detect production-like environments by `critical=true`, not by name.

## Find a flag (keys are opaque UUIDs)
```bash
curl -s "${AUTH[@]}" "$LD/flags/$PROJ?limit=20&summary=true&filter=query:JIMS2731" \
  | jq -r '.items[] | "\(.key)\t\(.name)"'
```
Matches name and key. A ticket number is not unique (`query:JIMS2731` → 2 flags) — show names before acting. `summary=true` is required at scale: without it every environment of every flag is returned (megabytes).

## One flag, all environments
```bash
curl -s "${AUTH[@]}" "$LD/flags/$PROJ/$KEY" \
  | jq '{key,name,temporary,variations:[.variations[].value],
         on:(.environments|to_entries|map({(.key):.value.on})|add)}'
```

## One flag, one environment (small payload)
```bash
curl -s "${AUTH[@]}" "$LD/flags/$PROJ/$KEY?env=production" | jq '.environments.production.on'
```

## Is this flag actually used? (before proposing removal)
```bash
curl -s "${AUTH[@]}" "$LD/flag-status/$PROJ/$KEY" \
  | jq -r '.environments | to_entries[] | "\(.key)\t\(.value.name)\t\(.value.lastRequested)"'
```
```
ci              inactive   2025-09-…
production      inactive   null
```
`name` ∈ `new` | `active` | `inactive` | `launched`. `lastRequested` is the only real evidence a flag is dead: `inactive` everywhere with old or null `lastRequested` means nothing evaluates it. "The code looks unused" is not evidence.

## Who changed this flag
```bash
curl -s "${AUTH[@]}" "$LD/auditlog?limit=10&spec=proj/$PROJ:env/production:flag/$KEY" \
  | jq -r '.items[] | "\(.date)\t\(.titleVerb)\t\(.member.email)"'
```
The `spec` triple is required; plain `?q=` does not filter by flag. `date` is epoch **milliseconds**: `date -r $((ts/1000))`.

## Code references
```bash
curl -s "${AUTH[@]}" "$LD/code-refs/statistics/$PROJ?flagKey=$KEY"
```
Counts only if the code-refs scanner runs in CI for the repo. Empty = "not scanned", not "not used".

## Responses

| Status / body | Meaning |
|---|---|
| `200` | fine (for semantic patches, verify the change landed) |
| `401 Invalid key` | token dead or revoked |
| `404` | wrong project, flag or environment key — list environments first |
| `429` | rate limited; back off ~4s |
| `Invalid account ID header` | no credential sent — the caller is broken, not the token |

Timestamps are epoch milliseconds, not ISO.
