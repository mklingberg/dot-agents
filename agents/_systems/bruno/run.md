# Bruno — run

Requests and flows for Verify: seed test people, create purchases, notify accounts/installments, inspect via PublicWebApi. Setup, prerequisites, secrets, environments: `config.md`. Time travel and ComposR checks: `diagnose.md`.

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

## Gotchas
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


