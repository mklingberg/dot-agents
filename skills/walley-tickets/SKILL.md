---
name: walley-tickets
description: "Draft and refine Mina Sidor (MS) stories and subtasks: format, AC, DoD, risk, labels. Triggers: 'write a story', 'draft Jira stories', 'break into subtasks', 'refine this story'."
---

System-agnostic ticket-writing guidelines. Main drafts with this skill; it never touches Jira itself (no ids, no REST, no auth).

<flow>
1. **Read first (Research).** Existing issues, a parent story, sprint contents → spawn Research with `agents/_systems/jira/read.md`; it returns key, summary, status and verbatim description.
2. **Draft** the full text (story + subtasks) in Markdown per `<story>` and `<subtasks>`. Ask only for what's missing: team (Magica or Merlin), Figma link, role, business value.
3. **Present** the exact text to the user. Wait for explicit approval of that text.
4. **Publish.** Spawn Publish with the handoff block (`delegate-subagents` → `references/publish-handoff.md`): one `user approved:` line per issue and per link or transition, plus the **exact approved text**. Publish posts it verbatim (Markdown → ADF via `agents/_systems/jira/md2adf.py`), never rewrites, and reports every key as a browse URL. Edits after approval → back to step 3.

Anything that creates, edits, comments, assigns or transitions is a write and needs approval of the specific change; reads never do.
</flow>

<story>
```
As a <role>
I want <capability>
So that <business value>
```
Stories need acceptance criteria. Structure, AC format, sizing and anti-patterns: `references/story-format.md`. Stories describe WHAT, not HOW.

Issue type: **Story** = user-facing capability · **Sub-task** = technical item under a story · **Bug** = defect · **Task** = technical work with no user story.

Figma link or design reference given → `references/figma-integration.md`: fetch the design, put the link under **Links**, derive AC and subtasks from it. No Figma tool reachable → keep the link and ask the user to describe the states that matter.
</story>

<subtasks>
- Technical directives, written so an agent or developer can execute them directly
- Split by frontend / backend; prefix `[BE]` `[FE]` `[TEST]` `[INFRA]` `[DATA]`
- Do not repeat story context — reference the parent
- 0.5–2 days each
- Final subtask is always `[TEST]`, verifying the parent's acceptance criteria

Titles, breakdown order, description style: `references/subtask-patterns.md`.
</subtasks>

<policy>
Publish enforces this before any create/edit/transition (`agents/_systems/jira/write.md` → pre-write check). Draft so it passes.

- **Project:** all issues go to Mina Sidor (MS).
- **Team:** every issue (story, subtask, bug, task) has a Teamy Team, **Magica** or **Merlin**. Ask the user if not obvious from context.
- **Labels whitelist:** `MyWalley`, `Risklevel-1`, `Risklevel-2`, `Frontend`, `Android` (plus `Risklevel-3`…`Risklevel-5` per below). **No `Backend` label exists — never apply it.** Ask before using any label not listed; never invent one.
- **Risk level:** every story carries `Risklevel-1` … `Risklevel-5`, 5 = highest. It is the PM's call, assigned when the story reaches *Up next* — when drafting, **propose a level and say it is a proposal**, don't assert one. Subtasks get no risk label; the parent does.
- **Risk ≥ 3 transition rule (DoD):** before the story deploys, the risk must be accepted per the risk-acceptance criteria and the decision documented as a comment on the story. Moving a ≥3 story toward production (*Ready for Prod*) without such a comment is blocked — report it, don't move it quietly.
- **Two scales exist; use the labels.** The org policy *Riskhantering* describes a Critical–Info scale in "riskfältet" (acceptance at medium or higher, assessed at refinement as part of Definition of Ready). The team DoD implements it as the `Risklevel-1–5` labels with the threshold at ≥3. The labels are what MS issues carry and the DoD is newer, so follow the labels. "The risk field" / Critical/High/Medium means the same policy under its older name — don't invent a Jira field.
- **Story points:** never part of a draft; the MS Story screen has none.

Sources (Research reads them via `agents/_systems/confluence/`): Definition Of Done (DOD), space `TM`, page `30867490` (updated 2025-03-04) · Riskhantering, space `Payments`, page `4242636856` (updated 2023-12-20).
</policy>

<refine>
Refining an existing story: Research reads it (key, summary, status, verbatim description, subtasks, labels, team). Check it against `references/story-format.md` and `references/subtask-patterns.md`:

- "As a / I want / So that" present; AC specific and testable
- Description structured (Background, Acceptance Criteria, Design, Links, Notes)
- Sized for one sprint; team assigned
- Subtasks technical, prefixed, 0.5–2 days; all AC covered; `[TEST]` subtask exists

Present before/after (issues found; summary old → new; description changes; subtasks to add/modify), get approval, then Publish rebuilds the description from the approved text — never from an edited flattened string.

Adding subtasks to an existing story: compare its AC with its existing subtasks, draft only the uncovered work (plus a missing `[TEST]`); new subtasks inherit the story's team.
</refine>

<approval_format>
```
📋 Story: <title>
Team: <Magica|Merlin>

As a … / I want … / So that …

Acceptance Criteria:
- [ ] …

Proposed risk level: Risklevel-N  (PM confirms at Up next)

Subtasks:
1. [PREFIX] Title (estimate)
N. [TEST] Acceptance test (estimate)
```
Ask: "Does this look good? Want me to create it in Jira?" Do not proceed until the user approves.
</approval_format>

<references>
| Read | When |
|---|---|
| `references/story-format.md` | Drafting or refining a story body |
| `references/subtask-patterns.md` | Breaking a story into subtasks |
| `references/figma-integration.md` | A Figma link or design reference was supplied |
</references>
