# Workflow — Open a pull request

<objective>
Take the current feature branch from review to an open PR. Never skip the review gate. Never open the PR without the user approving the exact title, body and target branch.
</objective>

## Step 1 — Read git context

```bash
git branch --show-current                        # source branch
git log --oneline origin/HEAD..HEAD              # commits not yet in target
git diff --stat origin/HEAD..HEAD                # changed files
git remote show origin | grep "HEAD branch"      # target, if unclear
```

## Step 2 — Review gate

**Default: run `code-review` on the whole branch** — merge-base with the target → `HEAD`, focused on blocking issues. Reviews of individual steps (per-plan Review, Implement verify) don't count: they never see the branch as a whole.

An earlier `code-review` run counts only if it covered the current `HEAD` SHA. Any commit since → review again.

Skip only when the user says so for this PR (e.g. a trivial dependency bump). Then write `Not code-reviewed: <user's reason>` above the Summary.

- Blocking issues found → present them, ask "fix first, or proceed anyway?"
  - fix first → stop
  - proceed anyway → record them in the PR body under `⚠️ Known issues`
- No blocking issues → continue

## Step 3 — Draft title and body

**Title** — derive from the branch name: strip the type prefix, split on `_`, the ticket (branch form per `SKILL.md` `<config>`) becomes a suffix, kebab-case becomes sentence case, max ~72 chars. Format: `Short description [TicketNo]`.
Example: `feature/MS6375_account-cancellation` → `Account cancellation [MS6375]`

**Body** — load `pr` and write the body with its template (Summary, Evidence, Merge Danger), then apply these rules on top:

- **One line of why** above the Summary visual — the problem this solves, in reviewer terms. The work item has the detail.
- **Evidence you observed, nothing else**, from Verify's report. Reviewers only see the PR: distil artefacts into the body, never cite local paths (Publish refuses them).
  - counts → before/after table, with environment and how counted
  - logs → 3–10 trimmed lines that prove the point, in a code block
  - responses → `diff` of the relevant fields, or "identical" plus the fields compared
  - screenshots → attachments (table below)

  Redact tokens and real customer data. State what wasn't covered. Verify not run → `Not verified: <what would verify it>`.
- **Blast radius names who and how many** — consumers, customers, money, data — not a single word.
- **One-way doors by default:** DB schema migrations, removing a feature flag (service per `SKILL.md` `<config>`) or its fallback path, breaking a public API or message contract, and anything that leaves the building — customer emails, notifications, invoices, payments. Rolling back the commit doesn't unsend them.
- **Domain language**: load `domain-knowledge`; there is no `GLOSSARY.md`.
- Append, when non-empty:
  ```markdown
  ## ⚠️ Known issues
  [blocking issues the user chose to merge anyway, from Step 2]

  ## Related work items
  [#12345]
  ```
- **Persona:** published as the user — no filler, no self-congratulation, no apologising for the diff size.

### Platform rendering

| Platform | Rendering limits | Notes |
|---|---|---|
| azdo | No Mermaid (renders as a raw code block) — use pseudocode, call tree, file tree or `diff`. Description ≤ 4000 characters; one visual, not a gallery. | Screenshots as attachments (via Publish), laid out in a table: label header row, ≤2 images per row, each `![alt](file.png =260x)`. Place the table as its own block, outside list items (inline images sit on the text baseline). |
| github | Mermaid renders | No `_systems/github` yet |

## Step 4 — Approve

```
📋 PR Preview
─────────────────────────────────────────
Title:       [title]
Source:      [source]
Target:      [target]
Draft:       No
Reviewers:   (none — add?)
Work items:  (none — add?)

Body:
[rendered]
─────────────────────────────────────────
Proceed? (yes / edit title / edit body / add work items / make draft)
```

Handle edits inline. Do not proceed on silence.

## Step 5 — Push and dispatch

On approval, main pushes the branch (`git push -u origin <source>`), then dispatches Publish with `user approved: open PR <source> → <target>` (repo too if ambiguous), the exact title, body and target, and the evidence file paths. The approval line itself must name action and target: Publish refuses a bare `user approved: open PR` even when the branches appear elsewhere in the prompt. Publish creates the PR verbatim and never pushes.

Apply the config's platform limits; say plainly what Publish couldn't do so the user can finish it in the web UI.

<success_criteria>
- [ ] Review run or confirmed, blocking issues resolved or recorded
- [ ] Evidence observed, or `Not verified: …`
- [ ] User approved exact title, body and target
- [ ] Branch pushed by main, PR created by Publish
</success_criteria>
