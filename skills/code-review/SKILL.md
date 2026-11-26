---
name: code-review
description: "Two-axis review (coding standards + spec) of changes since a commit, branch or merge-base, plus a surroundings pass feeding the debt ledger. Triggers: 'review this branch', 'review the PR', 'review since X'."
---

Two-axis review of the diff between `HEAD` and a fixed point the user supplies:

- **Standards** — does the code conform to this repo's documented coding standards?
- **Spec** — does the code faithfully implement the originating issue / PRD / spec?

Both axes run as **parallel sub-agents** so they don't pollute each other's context, then this skill aggregates their findings.

A **Surroundings** pass rides along in the Standards sub-agent but is not an axis: after reviewing the diff, it looks at the code around it and proposes Boy Scout refactors and entries for the repo's debt ledger ([DEBT-FORMAT.md](DEBT-FORMAT.md)). It never produces findings against the change.

## Process

### 1. Pin the fixed point

Whatever the user said is the fixed point — a commit SHA, branch name, tag, `main`, `HEAD~5`, etc. If they didn't specify one, ask for it.

Capture the diff command once: `git diff <fixed-point>...HEAD` (three-dot, so the comparison is against the merge-base). Also note the list of commits via `git log <fixed-point>..HEAD --oneline`.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here — not inside two parallel sub-agents.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. A path the user passed as an argument.
2. Issue references in the commit messages (`#123`, `Closes #45`, `!67`) — fetch with the repo's issue CLI (`gh`, `glab`) if available.
3. A PRD/spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available".

### 3. Identify the standards sources

Standards come from three places, most authoritative first:

1. **Project standards skills** — the project's own coding-standards / architecture skills. Find them via:
   - `AGENTS.md` / `CLAUDE.md`: if it names the standards skills, use those (deterministic).
   - Otherwise scan the available skills for ones whose name or description declares the project's coding standards or architecture, and read their `SKILL.md` plus any files it references.
2. **Repo docs** — `CONTRIBUTING.md`, `.editorconfig`, lint configs.
3. **Smell baseline** below — a fixed set of Fowler code smells (_Refactoring_, ch.3) that applies even when the project documents nothing.

Announce which standards sources you loaded; "nothing beyond the baseline" is valid. Two rules bind the baseline:

- **Documented standards override.** A project standards skill or repo doc always wins; where it endorses something the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation — and, like any standard here, skip anything tooling already enforces.

Each smell reads *what it is* → *how to fix*; match it against the diff:

- **Mysterious Name** — a function, variable, or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design's murky.
- **Duplicated Code** — the same logic shape appears in more than one hunk or file in the change. → extract the shared shape, call it from both.
- **Feature Envy** — a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps** — the same few fields or params keep travelling together (a type wanting to be born). → bundle them into one type, pass that.
- **Primitive Obsession** — a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches** — the same `switch`/`if`-cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery** — one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change** — one file or module is edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality** — abstraction, parameters, or hooks added for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains** — long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man** — a class or function that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest** — a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance, use composition.
- **Duplicated Arrange** (not Fowler) — the same setup statement in 2+ test methods of one class, or a test arranging what the class's shared setup already provides. → move it into the class's happy-path setup (data attribute, customization, fixture); each test keeps only what makes it its case.
- **Rule Workaround** (not Fowler) — a source comment that names an architecture or rule test class (e.g. `*RuleTests`), or explains that the code exists because of a rule; often a class added only to get past a check. → report it as a probable workaround; the fix is to change the design or propose an ADR, not to route around the rule.

### 4. Spawn both sub-agents in parallel

Send a single message with two `Agent` tool calls. Use the `general-purpose` subagent for both.

**Standards sub-agent prompt** — include:

- The full diff command and commit list.
- The **paths** of the standards sources you selected in step 3 — the general-purpose sub-agent inherits the parent's `AGENTS.md` and skills index, so it can open them by path. Paste the **smell baseline** in full, since it lives in this skill's body, which the sub-agent does not inherit.
- The path of [DEBT-FORMAT.md](DEBT-FORMAT.md) and the repo's ledger path (resolved per that file); say whether the ledger exists.
- The brief, in two parts, Part A finished before Part B starts:
  - "**Part A — Findings.** Report — per file/hunk where relevant — (a) every place the diff violates a documented standard: cite the standard (file + the rule); and (b) any baseline smell you spot: name it and quote the hunk. Distinguish hard violations from judgement calls — documented-standard breaches can be hard, but baseline smells are always judgement calls, and a documented repo standard overrides the baseline. Skip anything tooling enforces. Under 400 words."
  - "**Part B — Surroundings.** Only after Part A is complete. Scan the files the diff touches — outside the changed hunks — and their direct callers and callees. Never scan wider. Nothing here is a finding against the change. Report at most 3 new smells, strongest evidence first, each with quoted code. Triage each one: **Boy Scout** if it sits in a file the diff touches, the fix is cost S and behaviour-preserving, and tests the change already runs cover it — name those tests; otherwise **Ledger**, formatted as a DEBT-FORMAT.md entry. Then read the existing ledger: list entries whose location you scanned and still see (bump `Seen`), and entries whose smell or symbol is gone (prune). Under 150 words plus the entries."

**Spec sub-agent prompt** — include:

- The diff command and commit list.
- The path or fetched contents of the spec.
- The brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding. Under 400 words."

If the spec is missing, skip the Spec sub-agent and note this in the final report.

### 5. Aggregate

Present Standards Part A and the Spec report under `## Standards` and `## Spec` headings, verbatim or lightly cleaned. Do **not** merge or rerank findings — the two axes are deliberately separate (see _Why two axes_).

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Don't pick a single winner across axes — that's the reranking the separation exists to prevent.

After the summary, present Standards Part B under `## Surroundings`, in four groups: Boy Scout suggestions, proposed ledger entries, `Seen` bumps (flag any reaching 3 as Jira candidates), prune candidates. Omit empty groups.

### 6. Apply what the user approves

Skip if Part B reported nothing. Otherwise ask which items to apply (ask-user tool with multi-select if available). Nothing is applied unasked.

- **Boy Scout** — hand each approved item to the `Implement` agent in Spec Mode (see `delegate-subagents`): one refactor commit per item (message per the project's rules), behaviour unchanged, the named tests green. Never rewrite existing commits to place it before the feature.
- **Ledger** — write approved new entries, bumps and prunes to the ledger yourself, per DEBT-FORMAT.md. The ledger lives outside the repo: no commit.

## Why two axes

A change can pass one axis and fail the other:

- Code that follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Code that does exactly what the issue asked but breaks the project's conventions → **Spec pass, Standards fail.**

Reporting them separately stops one axis from masking the other.
