---
name: to-plan
description: "Convert current conversation into a standalone Claude-executable PLAN.md (no .planning/ needed). Trigger: 'turn this into a plan', after grill-me/grill-with-docs."
disable-model-invocation: true
---

<objective>
Synthesise the current conversation into one or more executable PLAN.md files.
Do NOT interview the user — context is already established.
</objective>

<rules>
- **2-3 tasks max per PLAN.md.** Split by subsystem or dependency order if more.
- **Task types:** `auto` = Claude can do it via CLI/API/tool. `checkpoint:human-verify` = Claude did it, human confirms visually. `checkpoint:decision` = human must choose before proceeding.
- **Testable behaviour → vertical slice.** For a task that builds or fixes behaviour, add one `<test>` per slice: the **seam** (public interface of the unit where the behaviour is observed), the assertion, and the command that runs it. One slice = one behaviour that the slice's implementation makes true: inputs sharing one rule may share a slice (a Theory over null/""/blank), separate rules get separate slices. `<test>` is **unit tests only** — the command filters to that test and runs in seconds; the tdd skill's integration-test branch doesn't apply here. `<verify>` runs that command. Implement owns the red → green loop; `<action>` describes the implementation only.
- **Failure cases.** For each behaviour, ask what breaks it, and give each case that applies its own slice: limits (empty, at the cap, one past it), cancellation and timeouts, flag off and on, missing/null/duplicate input, re-runs, ordering. Defects that escaped earlier plans were these cases, rarely the happy path. Unsure whether a case applies → `assumes:`.
- **Coverage.** Every behaviour named in `<action>` or `<done>` has its own `<test>` or a `<verify>` check. A behaviour with neither belongs in a slice or out of the plan.
- **Guards.** Behaviour that already works and the task must not break (typical in bug fixes: the neighbouring cases) gets `<test seam="…" guard="true">`: green from the start, no red run. Mark a guard only on evidence you read; unsure → leave it unmarked. Implement decides on the first run; a wrong label costs a Deviations note, not a stop.
- **Seams are your call.** Derive each seam from what the conversation agreed: the unit's public boundary the behaviour crosses (handler, validator, domain service, exported function), preferring where the repo's existing unit tests already sit. Behaviour observable only end-to-end (HTTP, DB, UI) gets no `<test>`: put that check in `<verify>`/`<verification>`. Show it in the breakdown (step 4) with a one-line reason when the choice is close — showing is the agreement. Behaviour itself still unclear → the user and you aren't aligned yet: say so and send it back to grilling instead of writing the task.
- **Runnable tests.** Run each `<test>` command's project once while planning (a build or an empty filter is enough). It can't run here (e.g. net48 tests on arm64) → record that in `<decisions>` and name the fallback check in `<verify>`: CI run, sibling project, build only.
- **Non-behavioural tasks** (config, docs, renames, infra) carry no `<test>`. Regenerated artefacts (snapshots, generated code) belong to the task whose change causes them, so every commit leaves the suite green.
- **Assumptions are visible.** Every decision the conversation didn't settle (a signature, where parsing lives, an edge-case rule) goes on an `assumes:` line in the breakdown (step 4) and in the plan's `<decisions>`, so the user can veto it before Implement builds on it.
- **No asking about path** — determine it and proceed.
</rules>

<process>

1. **Read slicing reference:**
   Read `~/.agents/skills/create-plans/references/scope-estimation.md` before deciding how to split tasks.

2. **Determine output path:**
   ```bash
   ls .planning/ 2>/dev/null && echo "EXISTS" || echo "MISSING"
   ```
   - **Exists** → use existing phase naming: `.planning/phases/XX-name/{phase}-{plan}-PLAN.md`
   - **Missing** → create it, infer phase name from conversation, write to `.planning/phases/01-[name]/01-01-PLAN.md`

   When creating `.planning/`, ignore it in the same action — plans are scratch and are
   never committed:
   ```bash
   grep -qxF '.planning/' .gitignore 2>/dev/null || echo '.planning/' >> .gitignore
   ```

3. **Extract tasks** from the conversation — every concrete agreed action becomes a task candidate.

4. **Confirm breakdown** — present inline, wait for confirmation before writing:
   ```
   ### {phase}-01-PLAN.md — [Subsystem]
   1. [Task name] [auto/checkpoint]
      seam: [interface] → [asserted behaviour] ([reason, if close call])
      fails on: [failure cases given their own slice]
      assumes: [decision not settled in the conversation] (omit if none)
   2. [Task name] [auto/checkpoint]

   ### {phase}-02-PLAN.md — [Subsystem] (if needed)
   ...

   Does this look right?
   ```

5. **Bind conventions.** Implement can't see `AGENTS.md`/`CLAUDE.md`; the plan's `<context>` is its only channel. Follow `<project_conventions>` in `~/.agents/skills/create-plans/SKILL.md`: embed the project and global skills each plan touches, and inline the `AGENTS.md` rules that govern its tasks — project rules only; instructions addressed to you as planner (e.g. "don't commit") don't belong in the plan. Any task with a `<test>` → embed `@~/.agents/skills/tdd/SKILL.md`.

6. **Write PLAN.md file(s)** using the template below.

7. **Hand off.** Execution is the `Implement` agent's job, not this skill's. Call the Skill tool with `delegate-subagents` to dispatch, or tell the user the plan path if they'd rather run it later.

</process>

<template>
```markdown
---
phase: XX-name
plan: {plan-number}
type: execute
---

<objective>
[What this plan accomplishes and why it matters]
Output: [Artifacts created]
</objective>

<decisions>
- [Decision settled in the conversation]
- Assumes: [decision not settled — shown as `assumes:` in the breakdown]
</decisions>

<execution_context>
@~/.agents/skills/create-plans/templates/summary.md
[If any checkpoint tasks:]
@~/.agents/skills/create-plans/references/checkpoints.md
</execution_context>

<context>
[If .planning/BRIEF.md and ROADMAP.md exist, reference them:]
@.planning/BRIEF.md
@.planning/ROADMAP.md
[If research exists:]
@.planning/phases/XX-name/FINDINGS.md
[If previous plan in same phase:]
@.planning/phases/XX-name/{phase}-{prev}-SUMMARY.md
[Relevant source files:]
@src/path/to/relevant.ext
[Conventions this plan touches (step 5):]
@.agents/skills/<relevant-skill>/SKILL.md
@~/.agents/skills/<relevant-global-skill>/SKILL.md
[If any task has a <test>:]
@~/.agents/skills/tdd/SKILL.md

[If standalone — replace above with:]
<inline_context>
Project: [1-line description]
Goal: [what this plan works toward]
Relevant files:
- path/to/file.ext
</inline_context>
</context>

<tasks>

<task type="auto">
  <name>Task N: [Action-oriented name]</name>
  <files>path/to/file.ext</files>
  [Behaviour tasks — one <test> per slice, guard="true" for already-working behaviour:]
  <test seam="[public interface]">[Asserted behaviour, expected value from the spec] — run: [test command]</test>
  <action>[What to do, how, and what to avoid and WHY]</action>
  <verify>[Command or check proving it worked; runs the <test> commands]</verify>
  <done>[Measurable acceptance criteria]</done>
</task>

<task type="checkpoint:human-verify" gate="blocking">
  <what-built>[What Claude automated]</what-built>
  <how-to-verify>
    1. Run: [command]
    2. Confirm: [expected behaviour]
  </how-to-verify>
  <resume-signal>Type "approved" to continue, or describe issues</resume-signal>
</task>

<task type="checkpoint:decision" gate="blocking">
  <decision>[What needs deciding]</decision>
  <options>
    <option id="a"><name>[Option]</name><pros/><cons/></option>
    <option id="b"><name>[Option]</name><pros/><cons/></option>
  </options>
  <resume-signal>[How to indicate choice]</resume-signal>
</task>

</tasks>

<verification>
- [ ] [Test command]
- [ ] [Build/type check]
- [ ] [Behaviour check]
</verification>

<success_criteria>
- All tasks completed and verification passes
- [Specific criteria from conversation]
</success_criteria>

<output>
Create `.planning/phases/XX-name/{phase}-{plan}-SUMMARY.md` using:
@~/.agents/skills/create-plans/templates/summary.md
</output>
```
</template>
