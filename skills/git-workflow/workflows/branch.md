# Workflow — Create a feature branch

<objective>
Create a correctly named git feature branch for a ticket and switch to it. Tracker, key format, prefixes and base branch come from `<config>` in `SKILL.md`.
</objective>

<naming_convention>
```
{type}/{TicketNo}_{short-description-in-kebab-case}
```

- `{type}` = the config's prefix for the ticket's issue type
- `{TicketNo}` = the config's branch form of the key (e.g. `MS6421` for `MS-6421`)
- Example: `feature/MS6375_account-cancellation`

Rules:
- Description is lowercase kebab-case, concise (2–5 words)
- Separator between ticket and description is `_` (underscore)
</naming_convention>

<process>
1. If branch type, ticket number, or description are not clear from context, ask the user before proceeding.
2. Confirm the branch is being created from the config's base branch (or ask if a different base is intended).
3. Run, with `{base}` = that branch:
```bash
git switch {base} && git pull
git switch -c {type}/{TicketNo}_{short-description}
```
4. Report the created branch name.
</process>

<success_criteria>
- Branch name matches the convention exactly
- User is on the new branch (`git branch --show-current`)
</success_criteria>
