# Jira — read recipes (GET only)

Research. Setup (`$B`, `$AUTH`, auth refill) is in `config.md`. Read-only, no approval needed.

## One issue
Always name the fields; the default response is thousands of lines of nulls.
```bash
curl -s "${AUTH[@]}" "$B/issue/MS-6548?fields=summary,status,assignee,labels,description,parent,subtasks,customfield_12035"
```

## JQL search
The endpoint is `/search/jql`; the old `POST /search` is deprecated (410 on new tenants).
```bash
curl -s "${AUTH[@]}" \
  --url-query 'jql=project=MS AND status="To be Refined" ORDER BY created DESC' \
  --url-query 'fields=summary,status,assignee,labels' \
  --url-query 'maxResults=50' \
  "$B/search/jql"
```
Multi-word values need quotes inside the JQL **and** `--url-query` (curl ≥ 7.87) around the whole clause; never interpolate JQL into a URL.

| Intent | JQL |
|---|---|
| Mine, open | `project=MS AND assignee=currentUser() AND statusCategory!=Done` |
| Current sprint | `project=MS AND sprint in openSprints()` |
| One team | `project=MS AND "Teamy Team"=Magica` |
| Subtasks of a story | `parent=MS-1234` |
| Recently touched | `project=MS AND updated > -7d ORDER BY updated DESC` |

Pagination is cursor-based: response is `{issues, nextPageToken, isLast}`; pass `nextPageToken` back until `isLast` is true. No `startAt`, no total — report what you counted and whether more pages exist.

## Comments
```bash
curl -s "${AUTH[@]}" "$B/issue/MS-6545/comment?maxResults=20"
```

## Reading ADF
Descriptions and comments come back as ADF JSON. Flatten for reading:
```python
def flatten(node):
    if isinstance(node, dict):
        if node.get("type") == "text": return node["text"]
        return "".join(flatten(c) for c in node.get("content", []))
    return "".join(flatten(c) for c in node)
```
Loses bullets and headings (fine for reading). **Never** flatten, edit and write back — that destroys formatting. Return the description text verbatim; don't paraphrase.

## Output shape (return exactly this to the parent)
One block per issue:
```
MS-6548 | <status> | <team or "no team"> | labels: <a, b or none>
summary: <summary>
description:
<flattened description text, verbatim>
subtasks: <KEY — summary (status)>, … or none
url: $JIRA_SITE/browse/MS-6548
```
Search results: one line per issue `MS-6548  To be Refined  Magica  — summary`, then pagination state (`isLast` / more pages). Summarise; no raw JSON unless asked for a field not covered.
