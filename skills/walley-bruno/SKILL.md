---
name: walley-bruno
description: "Run Bruno/Edge requests locally: test customers, purchases, notify flows. Triggers: 'add direct invoice', 'create a test customer'."
---

# Walley Bruno

Drive the `walley-bruno` collections from the CLI: seed test people, create purchases of a given
account type, notify accounts/installments, inspect results through PublicWebApi.

`$DEV_ROOT` means `${DEV_ROOT:-~/Dev}` — export `DEV_ROOT` to move the polyrepo root.

Repo: `$DEV_ROOT/walley-bruno`. Collection root for everything below:
`$DEV_ROOT/walley-bruno/Walley/collections/Edge`.

**Read `$DEV_ROOT/walley-bruno/AGENTS.md` before acting.** It is the domain map and always current with
the repo: environment × market table with partner IDs, `invoice_type` codes per product, request
template locations, ready-made scenario folders, old vs new dunning, partner selection, variable
ownership. This skill covers only how to get started and the recipes.

## Bootstrap

```bash
cd $DEV_ROOT/walley-bruno && npm install
az login && az account set --subscription "Walley - CORE"   # VPN required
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

## Recipe: create a customer and add a purchase

A purchase flow has no create-customer step — an AddInvoice for a generated person creates the
customer. (`PublicWebApi/Customers/Create customer.bru` creates a bare customer record with no
account, rarely what a test needs.)

1. Generate the person — `Edge/Test data/` (per market; see AGENTS.md for which file).
2. Mock credit data if the flow needs it — `Edge/Mock-service/Mocks/`.
3. AddInvoice for the product — `Edge/PaymentServiceV10/{B2C,B2B}/AddInvoice/AutoActivated/<Product>.bru`,
   or `Pending/` when it should not auto-activate.
4. Resolve IDs — `PublicWebApi/Customers/Get customer.bru` or the transaction search request.
5. Notify / pay — old process via Accounts, new dunning via Installments.

Before stitching requests by hand, check `Edge/Test scenarios/{B2C,B2B}/` and
`_Teamy Labs/Workflows/` — a matching sequence usually exists and runs at folder level.

Worked example, NO customer + DirectInvoice:

```bash
cd $DEV_ROOT/walley-bruno/Walley/collections/Edge
PW=$(az keyvault secret show --vault-name kv-walley-bruno-core \
  --name EDGE--ci-payment-service-password --query value -o tsv)
npx --no bru run 'Test data/Generate new NO person using local algorithm.bru' \
  --env 'CI - B2C - Norway' --sandbox=developer --output /tmp/person.json
# read regno/name/address from /tmp/person.json, then:
npx --no bru run 'PaymentServiceV10/B2C/AddInvoice/AutoActivated/DirectInvoice.bru' \
  --env 'CI - B2C - Norway' --sandbox=developer \
  --env-var payment_service_password="$PW" \
  --env-var registration_number=<regno> --env-var first_name=<..> --env-var last_name=<..> \
  --output /tmp/purchase.json
```

Separate `bru run` processes share no state — hence passing the person forward with `--env-var`.
Running a folder in one process, or using Bruno Desktop, chains automatically.

## Time travel (`SetDateForTest` / `AddDaysForTest`)

Edge (every env except Prod) lets most incoming requests — SOAP PaymentServiceV10 and Public Web
API REST — fake "now" per request. Verified in CI.

- `SetDateForTest: <value>` — parsed by `DateTime.TryParse`. Send a full timestamp with offset:
  `2026-10-05T14:30:00+02:00`. Time of day is kept; the offset is converted to server-local and
  dropped. A date-only value means local midnight (`22:00Z` the day before in CEST). An
  unparseable value is **silently ignored** — real time is used, no error.
- `AddDaysForTest: <int>` — advances the clock by days.
- The fake clock lasts for that request only; consumers and background work use real time.
  It keeps ticking from the set value, so events carry fractional seconds.
- `OrderDate` later than the faked date → `VALIDATION_ERROR` with no detail. Set it to the faked
  day or earlier.
- Bruno CLI cannot add a header per run. Use a request that already carries the header
  (`~SetDateForTest: {{set_date_for_test}}` — the `~` means disabled), or `curl`.
- **The clock only moves forward (ComposR).** ComposR versions each event by its Edge-stamped time
  and merges per field, last-writer-wins: account amounts, `paymentStatus`, every field. Once a
  scenario sends a date, every later Edge call for that customer carries `SetDateForTest` at or
  after it. A call without the header is stamped real now, earlier than any future fake date, so
  its fields lose silently:
  - real-time payment after `Notify Installment` (`SetDateForTest: {{next_installment_date}}`) →
    Edge shows the payment, ComposR keeps paid 0 (MS-6870);
  - payment stamped earlier than its notification (date-only, earlier time of day) →
    `paymentStatus` stays `NotPaid` (MS-6855).

  New transactions still index; only fields of already-written documents lose. Give every step an
  explicit, ascending time (notify `T`, pay `T+1h`, next notify `≥ T+1h`), or send no header at
  all. A customer hit by this stays wrong until real time passes the faked date: start over with
  a fresh person.

## ComposR / My Walley list-vs-detail checks

- Notification list (`HomeRoute`, source ComposR when `JIMS6711_Composr_Notifications` is on) vs
  details (`PaymentPlanSubpage`, Edge) are separate GraphQL calls sharing a normalised Apollo
  cache by notification id — a stale list field flips when details load. Compare
  `paymentStatus`, `totalAmountPaid`, `isInactive` between the two.
- What ComposR received: Azure Table Storage `events` in `stocomposruat` (`stocomposrci` for CI).
  The table is partitioned by UTC hour (`PartitionKey` = `yyyyMMddHH`), so always bound the
  partition: `--filter "PartitionKey ge '<yyyyMMddHH>' and EntityId eq '<notificationId>'"`. An
  `EntityId`-only filter scans the whole history and runs for tens of minutes. Backfill rows can
  be keyed by an older time, so "not in recent partitions" is inconclusive.
  Compare `ModifiedAt` (Edge version), `EnqueuedAt`, `PayloadType`, `Source`
  (`ServiceBus` vs backfill). Full row: `az storage entity show` with `--select Payload`.
- **CI data older than this Monday is stale.** CI's Edge DB is re-synced from prod weekly (Monday),
  so anything created before it — notifications, accounts, the events and ComposR documents built
  from them — can disagree with Edge and ids get reused. In CI, compare only data created this
  week, ideally created by the test itself via Bruno. Existing data: compare in **UAT**.

## Gotchas

- `kv-walley-bruno-core` is firewalled: off VPN, `az keyvault secret show` fails with
  `Client address is not authorized`. Connect the VPN first.
- Direct `curl` for Edge Public Web API tokens: `_Teamy Labs/Generate Tokens/` has ready token requests
  (`payments-manual-test-client` — most permissions on Edge Public Web API; `teamy-admin`; `mywalley`).
  The `Edge` collection uses `https://internal-sts-preprod.norionbank.se/token` with an `audience`
  field; `_Teamy Labs` uses `login-preprod.collector.se` with `audiences`. Always send
  `Accept: application/jwt, application/json` — with plain `application/json` you get an opaque
  token and a 401. Only `internal-sts-preprod` + `audience` was verified with curl.
- Run from the collection root, not the repo root, or unrelated `.bru` files pollute the parse.
- Scripts run collection → folder → request. Out of folder context, `invoice_type`,
  `activation_option`, `invoice_rows` and `order_number` are never set.
- The CI-B2C-Sweden env file sets `invoice_type: 3`, which overrides the per-request value:
  DirectInvoice and PartPayment requests silently create a CreditAccount. Pass
  `--env-var invoice_type=<n>` and check the account type Edge returns.
- SE annuities all run the new invoice process (`useNewInvoiceProcess=true`); NotifyAccounts
  notifies 0 of them. Use the Installments notify flow.
- `--sandbox=developer` is required wherever scripts `require()` (Edge helpers, `xml2js`).
- `DENIED_TO_PURCHASE` on credit accounts is a business denial — retry with a fresh person.
- IDs committed in env files are stale leftovers. Never assume they resolve.
- SE Skatteverket generation picks a random `skv_offset` each run, so it can return an already-used
  person. On a collision, or when Skatteverket is unreachable, switch to
  `_Teamy Labs/Generate Customers/SE Customer (Random).bru`.
- A raw `PaymentServiceV10` AddInvoice builds a **600-row** invoice —
  `PaymentServiceV10/folder.bru` sets `add_invoice_article_count: 600`. `Test scenarios/` overrides
  it to 5 rows / 2000; otherwise pass `--env-var add_invoice_article_count=5`.

## Deeper reference

In-repo SKILL.md files, readable directly: `plugins/bruno/skills/` (`bruno-using`,
`bruno-authoring`, `bruno-secrets`, `bruno-troubleshooting`, `bruno-install`) and
`plugins/edge/skills/` (`edge-authentication`, `edge-requests`, `edge-purchase`).
Writing new `.bru` files → `bruno-authoring`. Node e2e suites and their env overrides → repo
`README.md`.
