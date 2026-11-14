---
name: walley-feature-flags
description: "Walley feature-flag conventions: add, use, test, remove a flag. Triggers: 'add a feature flag', 'gate this behind a flag', 'test flag-gated code', 'remove the flag', 'flag naming'."
---

How Walley writes feature flags, in any stack. These are conventions for the code and the lifecycle; the flag service itself is operated by role agents (see Operations).

## Invariants

- **Gate every behaviour change.** Every merge to main deploys to all environments immediately, so each behaviour-changing change ships behind a flag. The flag defaults to `false`: new code is hidden on deploy.
- **Both halves exist.** A flag lives as a class/registry entry in code *and* as a flag in the flag service. The code key matches the service key byte for byte; a key matching nothing evaluates to the default forever, silently.
- **Naming.** Name = Jira ticket + PascalCase words, `JIMS####_Short_Description`; same name in code and in the service. Service key = `teamy-{guid}`, a fresh GUID (`uuidgen`), unrelated to the name. Older descriptive keys exist; new flags use the GUID form.
- **Typed access only.** Reference a flag through its typed class/registry entry, never a key string.
- **Lifecycle.** create (off) → merge and deploy → roll out one environment at a time (dev → ci → uat → production), verifying each → remove after full rollout in production.
- **Removal.** Inline the enabled path, delete the disabled path, the flag definition and the dead test setups. Cleanup in the flag service (archive) happens after the removal PR merges.
- **One-way door.** Removing a flag, or its fallback path, cannot be rolled back by toggling. Treat as a one-way door in review.
- **Test both paths.** Each flag-gated branch has a test with the flag on and one with it off.

## Where the details are

| Stack | Read |
|---|---|
| Backend (Teamy C# stack) | `references/backend.md` (create, use, test, remove in code); `references/backend-sdk.md` (DI and context wiring) |
| Frontend (`walley-my-walley-frontend`) | the project skill `ld-react` governs |

## Operations

Operations against the flag service itself (create the flag, check its state or last evaluation, toggle, roll out, archive) are done by role agents, not inline: Research reads state, Delivery creates (off) and rolls out. When the code side needs one of these, hand it off instead of calling the service.
