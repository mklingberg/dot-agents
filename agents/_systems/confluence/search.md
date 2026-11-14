# Confluence — search

Setup and space keys: `config.md`. Read-only.

<overview>
How to find the right page in a 48-space wiki with a decade of history.

Confluence text search is a term match with weak ranking. `text ~ "feature flag"`
in `TM` returns 16 pages whose top hit is *Clarity Event Tracking* — related to
nothing. `title ~ "feature flag"` returns 4, all correct. **Precision first,
then widen.**
</overview>

<the_ladder>
Work down this ladder. Stop at the first rung that yields good hits — going
straight to full-text costs tokens and returns noise.

**1. Title, scoped to a space**
```bash
curl -s -G "${AUTH[@]}" \
  --data-urlencode 'cql=space=TM AND type=page AND title ~ "feature flag"' \
  --data-urlencode 'limit=10' "$W/rest/api/search"
```

**2. Label** — human-curated, high signal
```bash
--data-urlencode 'cql=label="dod" AND type=page'
```

**3. Text, scoped to a space, newest first**
```bash
--data-urlencode 'cql=space=TM AND type=page AND text ~ "feature flag" order by lastmodified desc'
```

**4. Text across the likely spaces** — name them, don't search all 48
```bash
--data-urlencode 'cql=space in (EDGE,Gaia,CHEC) AND type=page AND text ~ "reservation" order by lastmodified desc'
```

**5. Page tree walk** — when search fails but you know roughly where it lives
```bash
curl -s "${AUTH[@]}" "$W/api/v2/pages/23855107/children?limit=25"
```
TM's tree is organised by topic (`DevOps / Tekniskt`, `Workflow`, `🔥 Produkter`,
`🔪 Testning`), so descending it is often faster than guessing search terms.
</the_ladder>

<where_to_look>
Pick spaces from the question, don't spray:

| Question is about | Spaces |
|---|---|
| Our own team, our workflow, our how-tos, DoD | `TM` |
| The main business system, core domain | `EDGE`, `Gaia` |
| Checkout | `CHEC` (Lambda) |
| Something spanning several teams, shared conventions | `Payments` — "Walley Wiki", the common wiki |
| Merchants, partners, partner support | `MS` — displayed "Payments" |
| Payments engineering / product | `PAY`, `PP` |
| Design / UX | `DG`, `WUX` |

Start at `TM` for anything about how *we* work, and `Payments` (Walley Wiki) for
anything that sounds like a company-wide convention. Neither `MS` nor `PAY` is
the general payments space — see the collision table in `config.md`.
</where_to_look>

<cql>
```
space = TM                     space in (EDGE,Gaia)
type = page                    type in (page,blogpost)
title ~ "deploy"               text ~ "feature flag"
label = "how-to"               creator = currentUser()
lastmodified >= now("-6m")     ancestor = 181764187
order by lastmodified desc
```
`~` is a fuzzy/term match, `=` is exact. Multi-word values need double quotes,
and the whole clause needs `--data-urlencode` — never interpolate into the URL.

`ancestor = <pageId>` restricts to a subtree; it is the sharpest filter
available once you know the section.
</cql>

<reading_results>
The v1 search result gives you, per hit: `title`, `lastModified`,
`resultGlobalContainer.title` (the space), `url` (relative — prefix with
`$W`, i.e. the site root: `$JIRA_SITE/wiki`),
and `excerpt`.

**Triage on the excerpt before fetching bodies.** Fetching 10 full pages to
answer one question is the main way this skill wastes context. Pick the
2–3 that look right, then `GET /api/v2/pages/{id}?body-format=storage`.

Judge each candidate on:
- **Recency** — `lastModified`. Anything older than ~18 months is suspect.
- **Space** — a page in `PAYM` ("PaymentsOld") is probably superseded.
- **Specificity** — a page titled exactly the thing beats a page mentioning it.
</reading_results>

<citing>
Report findings as claim + source, never bare prose:

```
Feature flags are cleaned up one week after release via a CleanUp sub-task.
  — "How to: Deploy av feature samt uppstädning av flaggor" (TM, updated 2025-11-04)
    $JIRA_SITE/wiki/spaces/TM/pages/…
```

If the best source is old, say "updated 2023 — may be stale". If two pages
conflict, show both. If the wiki genuinely doesn't answer it, say so and name
what you searched, so the user can tell you where to look instead.
</citing>

<search_is_not_the_index_of_truth>
**Some pages are unreachable by search but readable by id.** Verified: page
`4242636856` ("Riskhantering", space `Payments`) returns `200` from
`GET /api/v2/pages/4242636856`, while `title ~ "Riskhantering"` returns two
other pages and never it.

Consequences:
- **Absence from search is not absence from the wiki.** Before reporting
  `not found`, check whether any page you already read links to the thing — an
  id in a body always beats a query.
- A rung-by-rung search that comes up empty means "CQL didn't surface it", which
  is a weaker statement than "it isn't documented". Say the weaker thing.
</search_is_not_the_index_of_truth>

<gotchas>
- **Full-text ranking is poor.** Always try `title ~` first.
- **`order by lastmodified desc` on text searches**, or you get 2017 pages on top.
- **Don't search all 48 spaces.** Name the likely ones.
- **`totalSize` is the match count, not a quality signal** — 16 hits can be 16 wrong hits.
- **Excerpts are HTML-escaped** (`&quot;`, `&amp;`). Unescape before quoting.
- **Archived-in-spirit spaces** (`PAYM`, `X`) still return results.
- **Search misses readable pages** — see above. Prefer a linked id over a query.
- **Cite the space key, not the display name** — "Payments" is ambiguous between two spaces; `MS` and `Payments` are not.
</gotchas>

<find_docs_process>
Find-and-read procedure (read-only; answer with sources):

1. **Terms and spaces.** Restate the question, pick spaces from `<where_to_look>`. Can't map a system to a space → list spaces first (`$W/api/v2/spaces?limit=100`).
2. **Climb the ladder** — title-in-space → label → text-in-space → text-in-several-spaces → tree walk; stop at the first rung with good hits. Widen terms before scope: `~` does not stem, so use the noun the page would use (`reservation`, not `reserving`), and try Swedish (`Så fungerar…`) — the wiki is bilingual.
3. **Triage on excerpts, not bodies.** Pick 2–3 on recency, space, title specificity.
4. **Read the chosen pages** with `GET $W/api/v2/pages/<id>?body-format=storage`. Use the `content.id` from the hit — never construct or recall an id; a wrong id returns a body-less JSON object rather than a 404 (shows up later as `KeyError: 'body'`). Strip tags before reasoning, but keep `<ac:structured-macro>` contents (info panels, code, tables). An index page of children → walk `/children?limit=25` rather than reporting the index.
5. **Follow links in the body.** A `/wiki/spaces/<KEY>/pages/<ID>/…` URL is a direct answer and outranks search:
   ```bash
   grep -oE '/pages/[0-9]+' /tmp/body.html | sort -u
   ```
   Follow "see the Y page" links; don't re-search the target by title (the DoD links the risk-acceptance page by id, which CQL cannot find by title).
6. **Answer with sources** per `<citing>`. Stale or conflicting sources flagged; "not found" only after a direct id fetch was tried, not just search.

Done when: right spaces searched (not all 48), title/label before full text, a handful of pages read deliberately, every claim cited with title, space, date, URL, nothing written to Confluence.
</find_docs_process>
