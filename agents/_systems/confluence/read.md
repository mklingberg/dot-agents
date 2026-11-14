# Confluence — read

Setup, site, spaces and read-only rule: `config.md`. Read-only: no writes of any kind.

<overview>
Confluence Cloud via curl. Same site and same token as `_systems/jira` — one
Atlassian API token covers both products.

**The API is split and you cannot avoid it:** content lives on
v2 (`/wiki/api/v2`), but **search only exists on v1** (`/wiki/rest/api/search`).
v2 has no search endpoint; `GET /api/v2/search` returns 400.
</overview>

<auth>
Setup block, token handling and refill: `config.md` and `_auth.md`. Verify before anything else:
```bash
curl -s -o /dev/null -w "%{http_code}\n" "${AUTH[@]}" "$W/api/v2/spaces?limit=1"   # 200
```
</auth>

<spaces>
```bash
curl -s "${AUTH[@]}" "$W/api/v2/spaces?limit=100"          # id, key, name, type, homepageId
curl -s "${AUTH[@]}" "$W/api/v2/spaces?keys=TM"
```
There are ~48 spaces. **Page-level calls need `spaceId` (numeric), search needs `key`** —
`TM` is key `TM`, id `23887873`. Confusing the two produces a 400 that blames
the wrong field.
</spaces>

<reading>
**A page by id**, choosing a body format:
```bash
curl -s "${AUTH[@]}" "$W/api/v2/pages/30867490?body-format=storage"
```

| `body-format` | You get | Use for |
|---|---|---|
| `storage` | Confluence XHTML — `<ac:layout>`, `<ac:structured-macro>` | reading structure and macros |
| `atlas_doc_format` | ADF JSON, same shape as Jira | when you'd rather walk a tree |
| `view` | rendered HTML | never — it's lossy |

For *reading to the user*, strip tags from `storage` or flatten `atlas_doc_format`.
Do not paste raw storage XHTML into the conversation; it's mostly layout noise.

**Children** (page tree navigation — often better than search):
```bash
curl -s "${AUTH[@]}" "$W/api/v2/pages/23855107/children?limit=25"
```

**Labels** — a strong retrieval signal, curated by humans:
```bash
curl -s "${AUTH[@]}" "$W/api/v2/pages/30867490/labels"
```

**Pagination** is `_links.next`, a **relative** path. Prefix it with `$W`:
```python
nxt = d.get("_links", {}).get("next")
url = W + nxt if nxt else None
```
</reading>

<gotchas>
- **Search is v1 only.** `/api/v2/search` 400s. Use `/rest/api/search?cql=…`.
- **Search doesn't cover everything the API serves.** Pages exist that `GET /api/v2/pages/{id}` returns `200` for and CQL never finds. Always prefer an id linked from another page over a search result.
- **Basic auth, not bearer.**
- **`spaceId` (numeric) for page-level calls, `key` for CQL.** Not interchangeable.
- **`_links.next` is relative** — prefix with `$W` or you'll request the wrong host.
- **`view` format is lossy.** Prefer `storage` or `atlas_doc_format`.
- **Space key `MS` is "Payments", not Mina sidor.** See `config.md`.
</gotchas>
