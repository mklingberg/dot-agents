# Roadmap Runs — auto-chain, hard stops, parallel waves

Read when executing an approved `.planning/` ROADMAP: plan-to-plan chaining, the
points that stop for the user, and parallel waves.

## Create-Plans Pipeline

```
.planning/
├── BRIEF.md
├── ROADMAP.md
├── ISSUES.md             # deferred enhancements
└── phases/01-foundation/
    ├── 01-01-PLAN.md     # main agent writes
    └── 01-01-SUMMARY.md  # Implement writes (existence = done)
```

## Plan Completion → Next Plan

**Auto-chain through an approved roadmap.** When the ROADMAP is approved, running
its plans is within established scope — after Implement completes + Review passes (+ Verify passes, when the app runs),
proceed directly to the next `*-PLAN.md` without waiting for a fresh go-ahead.
Post the progress tree and roll on.

**Stop and ask the user only at hard stops** — the points where the plan can't be
followed without your input, i.e. a reason in `exit-handling.md` the orchestrator can't resolve itself:
- `checkpoint:human-verify` / `checkpoint:human-action`
- `architectural-decision` / `deviation-unclear` / `checkpoint:decision` the
  parent can't settle from BRIEF/ROADMAP/ISSUES/patterns
- Review FAIL where the spec/plan is wrong (not a trivial fix)
- `auth-required` with no usable creds
- Debug-loop cap reached
- Any Publish in-name or gated action (needs the user's approval of exact text)
- Verify `AUTH-REQUIRED`, or Verify `FAIL` after one Debug → Implement retry

Everything else — the successful, plan-following path — rolls forward. Report the
full run to the user when the roadmap completes or a hard stop is hit.

## Progress tree

Post at each plan boundary (Review/Verify passed, before the next spawn), at every
hard stop, and when the run ends. Rebuild it each time from `.planning/` with the
planning skill's progress rule. Fenced code block, this shape:

```
● Plan  <repo> · <done>/<total> plans
├─ ✓ 01 <phase> · 1/1
├─ ◐ 02 <phase> · 10/11
│    └ ✓ 10 done
│    ○ 02-11 <objective, first line>
└─ ○ 03 <phase> · 0/3
```

✓ done · ◐ current phase or plan in flight · ○ pending. Fold the current phase's
done plans into one count line and list its open plans. Other phases get one line each.

## Parallelism

Gate on **dependency**, not files:
- **Independent plans** (neither reads the other's output) → spawn in parallel,
  each **isolated** (a git worktree per plan, if your harness offers it). Cap
  waves at 4. After all complete, merge the resulting branches sequentially;
  resolve conflicts at merge.
- **Dependent plans** (B reads A's code) → sequential, no isolation.

Without filesystem isolation, run independent plans **sequentially** instead. A
parallel mechanism that shares task state rather than isolating the filesystem is
safe only for plans whose file sets are disjoint.

Batch Review: one call with all PLAN.md paths after the wave completes.
