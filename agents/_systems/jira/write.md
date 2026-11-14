# Jira — write recipes (mutating)

Delivery only. Setup (`$B`, `$AUTH`, ids, reporter accountId) is in `config.md`; verify auth first. Policy text: skill `walley-tickets` `<policy>`.

**Gate: every write here publishes in the user's name and needs the exact approved text in the spawn prompt (`user approved: …` + the text).** No approved text, or the request differs from it → exit and report; never draft, rephrase or "improve" it. Comments post under the token's account, not as an AI. Every transition is gated too: approval names the issue and target status.

## Pre-write check (before every create / edit / transition)
1. **Team** — `customfield_12035` is `Magica` or `Merlin` on the issue (create: in the payload; edit/transition: read it first). Missing → stop, report.
2. **Labels** ⊆ `MyWalley`, `Risklevel-1`…`Risklevel-5`, `Frontend`, `Android`. **`Backend` is never allowed**; unknown label → stop, report. `labels` on PUT **replaces** the array: read existing, send the union.
3. **Risk** — new stories: the label is the PM's call at *Up next*; send only if the approved text includes it. Transition of a `Risklevel-3/4/5` story toward *Ready for Prod*: a risk-acceptance comment must exist (read comments); none → stop, report, don't move it.
4. Required fields present; no story points.

## Build the body (ADF only via the script)
Write the approved Markdown to a temp file verbatim, then:
```bash
python3 ~/.agents/agents/_systems/jira/md2adf.py < /tmp/desc.md > /tmp/desc.json   # non-zero exit → stop, report stderr
```
Embed with `python3` (`json.load`) into the payload file — never paste ADF into a shell string. Syntax in `adf.md`.

## Create story
```python
import json, os
desc = json.load(open("/tmp/desc.json"))
json.dump({"fields": {"project": {"key": "MS"}, "issuetype": {"id": "10001"},
  "summary": "<approved summary>", "description": desc,
  "reporter": {"id": os.environ["ATLASSIAN_ACCOUNT_ID"]},
  "customfield_12035": {"value": "Magica"}, "labels": ["Frontend"]}},
  open("/tmp/story.json", "w"))
```
```bash
curl -s "${AUTH[@]}" -X POST -H "Content-Type: application/json" --data @/tmp/story.json "$B/issue"
```
Returns `{"id","key","self"}`; keep the key for subtasks. Report `$JIRA_SITE/browse/<KEY>`.

## Create sub-task
Same endpoint; `issuetype` `{"id":"10003"}` (not by name — Sub-Bug `10100` also exists), `"parent": {"key": "<story key>"}`, team inherited from the story. One at a time, check each response; on a 400 stop and report (don't leave a half-created set unmentioned). 400 causes: story points, markdown description, missing reporter — see `config.md`.

## Update fields
```bash
curl -s "${AUTH[@]}" -X PUT -H "Content-Type: application/json" --data @/tmp/update.json "$B/issue/MS-6548"
```
`204` + empty body = accepted (don't parse as JSON). Read current state first; never write blind. A description edit is a fresh ADF document from the approved text.

## Comment
`POST $B/issue/KEY/comment` with `{"body": <ADF doc>}` → `201` + comment `id` (keep it; `DELETE $B/issue/KEY/comment/ID` is the undo).

## Transition
Ids are per-workflow and per-current-status — never hardcode or reuse:
```bash
curl -s "${AUTH[@]}" "$B/issue/MS-6548/transitions"        # discover now; match the request against to.name
curl -s "${AUTH[@]}" -X POST -H "Content-Type: application/json" --data '{"transition":{"id":"<id>"}}' "$B/issue/MS-6548/transitions"
```
Two plausible `to.name` matches → stop, report both. Run the pre-write check (risk rule) first.

## Assign
```bash
curl -s "${AUTH[@]}" -X PUT -H "Content-Type: application/json" --data "{\"accountId\":\"$ATLASSIAN_ACCOUNT_ID\"}" "$B/issue/KEY/assignee"
```
Others: `GET $B/user/search?query=<name or email>`; `null` unassigns.

## Confirm
Re-read the changed fields (`read.md`) and report the new state plus browse URL; a 2xx means accepted, not that the value is right.
