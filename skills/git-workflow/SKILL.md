---
name: git-workflow
description: "Branch, PR and review-reply workflow. Triggers: 'create a branch', 'start working on MS-1234', 'open a PR', 'write the PR', 'PR comments', 'reply to review'."
---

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
