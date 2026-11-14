---
name: git-workflow
description: "Branch, PR and review-reply workflow. Triggers: 'create a branch', 'start working on <ticket>', 'open a PR', 'write the PR', 'PR comments', 'reply to review'."
---

<config>
Site-specific. Fork the skill, edit this block, leave the rest alone. Workflows read their values from here.

| Setting | Value |
|---|---|
| Tracker | Jira; ticket keys look like `MS-1234` |
| Ticket in branch/title | Key without the dash: `MS1234` |
| Issue type → branch prefix | Story → `feature`, Task → `task`, Bug → `bug` |
| Base branch | `main` |
| Hosting platform | `azdo` (row in `workflows/open-pr.md` § Platform rendering) |
| Platform limits | Reviewers can't be added (the PAT lacks Identity scope) — Delivery reports it; the user adds them in the web UI |
| Feature-flag service | LaunchDarkly |
</config>

<routing>
Route on what the user asked for — do not ask a menu question.

| User intent | Read |
|---|---|
| "create a branch", "new branch", "start working on [ticket]" | `workflows/branch.md` |
| "open a PR", "write the PR", "ready to merge" | `workflows/open-pr.md` |
| "PR comments", "reply to review", "respond to feedback" | `workflows/respond-to-review.md` |
</routing>

<principles>
- System-agnostic: this skill drafts text and runs local git. Talking to the hosting platform (create PR, fetch threads, post replies) is Delivery's job (`_systems/<platform>`); Research fetches review threads.
- The user approves the exact text before anything is published. Main pushes the branch as part of that approval; Delivery never pushes.
- PRs and replies are published as the user: no filler, no apology unless something broke.
</principles>
