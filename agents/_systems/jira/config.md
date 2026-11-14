# Jira — config

Site, ids, auth. Recipes: `read.md` (GET only; Research), `write.md` (mutating; Delivery only). Drafting rules and policy: skill `walley-tickets`.

| Setting | Value |
|---|---|
| Site | `$JIRA_SITE` — keychain item `atlassian-site` |
| Auth | basic `$ATLASSIAN_USER` : `$ATLASSIAN_PAT` — keychain `atlassian-user` / `atlassian-token`. Shared with Confluence |
| API | REST v3 — `$JIRA_SITE/rest/api/3`. **No Atlassian MCP**; plain curl works in any harness |
| Project | `MS` — "Mina sidor", company-managed (classic), Scrum |
| Issue type ids | Epic `10000` · Story `10001` · Task `10002` · Sub-task `10003` · Bug `10004` · Sub-Bug `10100` (pick by id; Sub-Bug ≠ Sub-task) |
| Teamy Team | `customfield_12035` (select) `{"value":"Magica"}` \| `{"value":"Merlin"}` — required on every issue |
| Sprint | `customfield_10007` · Epic Link `customfield_10003` |
| Required on create | `project`, `issuetype`, `summary`, `reporter` (omitting reporter fails even though the UI fills it) |
| Story points | not on the MS Story screen — **do not send** (`customfield_11072`/`customfield_10008` 400 with "field cannot be set") |
| Reporter accountId | `$ATLASSIAN_ACCOUNT_ID` — resolved live each session, never stored (below) |

Auth refill pattern: `~/.agents/agents/_systems/_auth.md`. Setup for every call (the site URL and email are personal and this repo is public, hence keychain):

```bash
. ~/.config/secrets/secret-env.sh && secret_env ATLASSIAN_USER ATLASSIAN_PAT JIRA_SITE
: "${JIRA_SITE:?not set — register it: ~/.config/secrets/register-secret.sh atlassian-site}"
AUTH=(-u "$ATLASSIAN_USER:$ATLASSIAN_PAT")
B="$JIRA_SITE/rest/api/3"
```

Basic auth, **not** `Authorization: Bearer` (a bearer token gets a 401 that doesn't mention the scheme). A 401/403 means a malformed request (quoting, `AUTH` not an array), not missing access — the same token serves Confluence.

Verify auth first: `curl -s -o /dev/null -w "%{http_code}\n" "${AUTH[@]}" "$B/myself"` → expect `200`.

## Reporter accountId
Required as `reporter` on create and as self-assign target. Resolve once per session; never hardcode or store:
```bash
export ATLASSIAN_ACCOUNT_ID=$(curl -s "${AUTH[@]}" "$B/myself" | python3 -c 'import json,sys; print(json.load(sys.stdin)["accountId"])')
```

## Discovery (when something doesn't fit this file — then update this file)
```bash
# custom field ids by name
curl -s "${AUTH[@]}" "$B/field" | python3 -c "
import json,sys
for f in json.load(sys.stdin):
    if 'team' in f['name'].lower(): print(f['id'], f['name'])"
# issue types in the project
curl -s "${AUTH[@]}" "$B/issue/createmeta/MS/issuetypes?maxResults=50"
# required fields + allowed values for one type
curl -s "${AUTH[@]}" "$B/issue/createmeta/MS/issuetypes/10001?maxResults=100"
# labels actually in use (the global /label endpoint lists the whole tenant — useless)
curl -s -G "${AUTH[@]}" --data-urlencode 'jql=project=MS AND created > -180d' \
  --data-urlencode 'fields=labels' --data-urlencode 'maxResults=100' "$B/search/jql"
```
`createmeta` is the authority on what a create accepts; read it when a create 400s.
