# Bruno — config

Drive the `walley-bruno` collections from the CLI: seed test people, create purchases of a given
account type, notify accounts/installments, inspect results through PublicWebApi.

`$DEV_ROOT` means `${DEV_ROOT:-~/Dev}` — export `DEV_ROOT` to move the polyrepo root.

Repo: `$DEV_ROOT/walley-bruno`. Collection root for everything below:
`$DEV_ROOT/walley-bruno/Walley/collections/Edge`.

**Read `$DEV_ROOT/walley-bruno/AGENTS.md` before acting.** It is the domain map and always current with
the repo: environment × market table with partner IDs, `invoice_type` codes per product, request
template locations, ready-made scenario folders, old vs new dunning, partner selection, variable
ownership. This skill covers only how to get started and the recipes.

Recipes: `run.md` (requests and flows; Verify, ad-hoc test data), `diagnose.md` (ComposR / Azure Table checks, time travel; Debug). Secrets: `~/.agents/agents/_systems/_auth.md` (keychain mechanism; Bruno's own secrets live in Azure Key Vault, below).

## Prerequisites — callers exit `auth-required`, never prompt

- **VPN** connected. `kv-walley-bruno-core` is firewalled: off VPN, `az keyvault secret show` fails with `Client address is not authorized`.
- **Interactive `az login`** with subscription `Walley - CORE`. A subagent cannot do this: on an expired login or missing VPN, exit `auth-required` (task, exact error, `az login && az account set --subscription "Walley - CORE"`) instead of prompting or retrying.

## Bootstrap

```bash
cd $DEV_ROOT/walley-bruno && npm install
az login && az account set --subscription "Walley - CORE"   # VPN required; interactive — see Prerequisites
```

Run from the collection root, always with `--sandbox=developer`. `npx --no bru` runs the repo's
pinned CLI (4.0.0); `npx @usebruno/cli` pulls the latest (4.3.0+), which writes generated
variables back into the tracked `collection.bru` and environment files.

```bash
cd $DEV_ROOT/walley-bruno/Walley/collections/Edge
npx --no bru run '<request>.bru' --env 'CI - B2C - Sweden' --sandbox=developer
```

The CLI cannot resolve `{{$secrets...}}`. Fetch from `kv-walley-bruno-core` and inject:

| Variable | Secret |
|---|---|
| `payment_service_password` / `invoice_service_password` | `EDGE--ci-payment-service-password` |
| `payment_service_username` / `invoice_service_username` | `EDGE--ci-payment-service-username` |
| `public_web_api_client_secret` | `EDGE-CARLOS--curity-preprod-payments-manual-test-client` |

```bash
az keyvault secret show --vault-name kv-walley-bruno-core --name <secret> --query value -o tsv
```

**Keep the value in a shell variable and pass it expanded** — `--env-var
payment_service_password="$PW"`, never the literal. `--env-var` puts whatever it receives in
the process argument list, where `ps` shows it to every local user for the life of the run;
that much is unavoidable with this CLI, but a literal additionally lands in shell history and
in any transcript of the session, which is not. Don't echo it, don't write it to a file, and
don't inline it "just to test" — prefer running a folder in one process, which needs the
injection once instead of per request.

Environments are named `CI - B2C - Sweden|Norway|Finland|Denmark`, `CI - B2B - Sweden|Norway|Finland`,
`UAT - B2C - Sweden|Norway|Finland`. Pick country **and** customer type; partner IDs and currency
come with it.

## Deeper reference

In-repo SKILL.md files, readable directly: `plugins/bruno/skills/` (`bruno-using`,
`bruno-authoring`, `bruno-secrets`, `bruno-troubleshooting`, `bruno-install`) and
`plugins/edge/skills/` (`edge-authentication`, `edge-requests`, `edge-purchase`).
Writing new `.bru` files → `bruno-authoring`. Node e2e suites and their env overrides → repo
`README.md`.
