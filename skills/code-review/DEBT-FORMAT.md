# Debt ledger format

One ledger per repo: `~/.agents/debt/<repo>.md`. `<repo>` is the last path segment of
`git remote get-url origin` without `.git`; no remote → the repo root's directory name. Every
worktree of a repo shares one ledger. Create the file and `~/.agents/debt/` on first write.

The ledger holds smells found **outside** a change's diff that were too costly or too far away
to fix in it. Readers: `code-review` (adds, bumps, prunes) and `planning` (offers entries as prep
tasks). Nothing is written without the user approving the specific entry.

## Entry

```markdown
## D-<n>: <smell> in <Symbol>

- **Location:** `<path>` → `<Type.Member>` (symbol, not line — lines drift)
- **Evidence:** <quoted code, ≤5 lines, or a one-line description of the shape>
- **Fix:** <the smell's fix, applied to this code>
- **Cost:** S | M | L (S = one refactor commit; L = needs its own plan)
- **Covered by tests:** yes | no | partial — <which test class, if any>
- **First seen:** <YYYY-MM-DD> `<short sha>`
- **Seen:** <count>
```

`<n>` increments from the highest existing id; ids are never reused.

## Rules

- **Evidence required.** No quoted code or concrete shape → no entry.
- **Dedupe** by location + smell. A match bumps `Seen` instead of adding an entry.
- **Seen ≥ 3** → propose promoting it to a Jira ticket; once promoted, replace the body with the
  ticket key and delete the entry when the ticket closes.
- **Prune** when a reviewer revisits the location and the smell is gone or the symbol no longer
  exists.
- **Cap 30 entries.** Over the cap, propose dropping the lowest `Seen`, oldest first.
