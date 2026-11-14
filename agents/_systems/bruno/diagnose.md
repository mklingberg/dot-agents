# Bruno — diagnose

ComposR / My Walley and time-travel checks for Debug. Setup, prerequisites, secrets: `config.md`. Request recipes: `run.md`.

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

