# Confluence — config

Site, auth, space keys. Recipes: `read.md` (auth check, endpoints, page reads), `search.md` (search ladder, CQL, citing). Research owns all Confluence reads. Main run reads this file only for `domain-knowledge` (space-key map, collision table) and its `sync-domain.md` workflow — the one documented exception to "main never reads `_systems`".

| Setting | Value |
|---|---|
| Site | `$JIRA_SITE/wiki` — `$JIRA_SITE` from keychain item `atlassian-site` |
| Auth | basic `$ATLASSIAN_USER` : `$ATLASSIAN_PAT` (keychain `atlassian-user` / `atlassian-token`); refill: `~/.agents/agents/_systems/_auth.md` |
| APIs | reads on **v2** `/wiki/api/v2`; search only on **v1** `/wiki/rest/api/search` |
| Scope | **read-only.** Writing is deferred and untested; when added, confined to `TM` with per-page confirmation. Every other space stays read-only permanently |
| Own team space | `TM` — "Teamy McTeamface", spaceId `23887873`, homepage `23855107` |
| Main business system | `EDGE` (Edge) and `Gaia` |
| Checkout | `CHEC` (Lambda) |
| Cross-team / shared concerns | `Payments` — displayed as **"Walley Wiki"** |
| Merchant services, partner support | `MS` — displayed as **"Payments"** |
| Also payments-adjacent | `PAY` (Payments IT) · `PP` (Payments Product) · `PAYM` (PaymentsOld) |
| Author accountId | resolve live, never stored: `curl -s "${AUTH[@]}" "$W/rest/api/user/current"` → `.accountId` |

```bash
. ~/.config/secrets/secret-env.sh && secret_env ATLASSIAN_USER ATLASSIAN_PAT JIRA_SITE
: "${ATLASSIAN_USER:?not set — see _auth.md}"
: "${JIRA_SITE:?not set — register it: ~/.config/secrets/register-secret.sh atlassian-site}"
W="$JIRA_SITE/wiki"
AUTH=(-u "$ATLASSIAN_USER:$ATLASSIAN_PAT")
```

`AUTH` must stay an array, expanded `"${AUTH[@]}"` (zsh does not word-split a plain string). A 401/403 means a mangled request, not missing access — fix quoting before concluding anything about permissions.

## Read-only

No page creation, edits, labels or comments. Asked for a write: say Confluence is read-only today and the write path needs building and testing against the live API first. Don't improvise a `POST` from memory.

## Space-key collision

**Four spaces cluster around the word "Payments" and none mean what you'd guess.** Resolve by key; state the key when citing.

| Key | Displayed name | Actually contains |
|---|---|---|
| `Payments` | Walley Wiki | **cross-team shared concerns** — the common wiki |
| `MS` | Payments | **merchant services / partner support** |
| `PAY` | Payments IT | payments engineering |
| `PP` | Payments Product | payments product |
| `PAYM` | PaymentsOld | superseded — still returns search hits |

**Confluence space `MS` is not the Jira project `MS`.** Jira `MS` is Mina sidor; Confluence `MS` is merchant services.

When a space is mentioned by name, resolve it to a key before querying — the name the user says is often another space's key:

```bash
curl -s "${AUTH[@]}" "$W/api/v2/spaces?limit=100" | grep -i "<name>"
```

## Retrieval honesty

The wiki is deep, old and partly superseded. Every fact reported carries **page title, space key, last-modified date, URL**. Older than ~18 months: say so. Two pages disagree: report both, say which is newer. Nothing good found: say so, and name what was searched.
