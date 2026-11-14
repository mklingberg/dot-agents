# LaunchDarkly — write recipes (mutating)

Publish and Verify only. Setup, policy and environment rules are in `config.md`; verify auth with `read.md` → "Who am I" before the first write. No dry-run, no undo.

| Action | Gate |
|---|---|
| Create flag (starts off everywhere) | **ungated** — no approval needed, only when the spawn prompt explicitly asks |
| Toggle/target in `$LD_DEV_ENV` | **ungated for Verify only** (Publish refuses: out of scope); record the prior state first and restore it afterwards |
| Toggle/target in `ci`, `uat` | **gated** — approval with flag key + name, environment list, instruction |
| Rollout / any targeting change in `production` | **gated** — same approval; production last, after `ci` and `uat` verified |
| Rename / retag | **gated** |
| Archive (after the removal PR merged) | **gated** |
| Delete | **gated**, only when the user explicitly said delete |

Never write to an environment other than `$LD_DEV_ENV`, `ci`, `uat`, `production`.

## Create a boolean flag (ungated)
```bash
curl -s -X POST "${AUTH[@]}" -H "Content-Type: application/json" \
  "$LD/flags/$PROJ" -d '{
    "key": "teamy-'"$(uuidgen | tr A-Z a-z)"'",
    "name": "JIMS1234_Some_Flag",
    "temporary": true,
    "variations": [{"value": true}, {"value": false}],
    "defaults": {"onVariation": 0, "offVariation": 1}
  }'
```
- `name` = the C# class name; `key` = the GUID already in the class `Keyname` (`teamy-<guid>`), not a new one.
- **Variation order is the contract**: index 0 = `true` = on-variation. Reversed, the flag silently means the opposite of its name.
- `409` = key exists. New flags are off in every environment; enabling is the rollout step.
- Confirm afterwards with `read.md` → "One flag, all environments".

## Toggle in one environment (semantic patch)
```bash
curl -s -X PATCH "${AUTH[@]}" \
  -H "Content-Type: application/json; domain-model=launchdarkly.semanticpatch" \
  "$LD/flags/$PROJ/$KEY" \
  -d '{"environmentKey":"ci","instructions":[{"kind":"turnFlagOn"}]}'
```
- The `domain-model=launchdarkly.semanticpatch` Content-Type is mandatory. Without it the body is parsed as JSON patch: a confusing 400, or a `200` that changed nothing.
- Other instruction kinds: `turnFlagOff`, `addUserTargets`, `removeUserTargets`, `updateFallthroughVariationOrRollout`.
- `environmentKey` is a scalar: one PATCH per environment, no bulk call.

### Several environments
```bash
for ENV in "$LD_DEV_ENV" ci uat; do
  CODE=$(curl -s -o /tmp/ld-out.json -w '%{http_code}' -X PATCH "${AUTH[@]}" \
    -H "Content-Type: application/json; domain-model=launchdarkly.semanticpatch" \
    "$LD/flags/$PROJ/$KEY" \
    -d "{\"environmentKey\":\"$ENV\",\"instructions\":[{\"kind\":\"turnFlagOn\"}]}")
  echo "$ENV -> $CODE"
  [ "$CODE" = "200" ] || echo "FAILED: $(cat /tmp/ld-out.json)"
  sleep 4
done
```
429 starts after ~10 consecutive PATCHes; `sleep 4` clears it. Check every status — a swallowed 429 leaves the flag on in some environments and off in others while the shell reports success. Then verify the real state instead of trusting the loop:
```bash
curl -s "${AUTH[@]}" "$LD/flags/$PROJ/$KEY" \
  | jq -r '.environments | to_entries[] | select(.value.on) | .key'
```
Rollout still follows config order, one environment verified before the next; this loop is for dev/ci/uat only when approved together.

## Rename / retag (JSON patch, not semantic)
```bash
curl -s -X PATCH "${AUTH[@]}" -H "Content-Type: application/json" \
  "$LD/flags/$PROJ/$KEY" \
  -d '[{"op":"replace","path":"/name","value":"JIMS1234_New_Name"}]'
```
Flag-level metadata is standard JSON patch (an array, no `environmentKey`); environment targeting is semantic patch. Mixing them is the most common 400.

## Archive (reversible — the default cleanup)
Precondition: the removal PR is merged and `read.md` → "Is this flag actually used?" shows `inactive` in every environment.
```bash
curl -s -X PATCH "${AUTH[@]}" -H "Content-Type: application/json" \
  "$LD/flags/$PROJ/$KEY" \
  -d '[{"op":"replace","path":"/archived","value":true}]'
```
Confirm via a GET before declaring cleanup done.

## Delete (permanent)
```bash
curl -s -X DELETE "${AUTH[@]}" "$LD/flags/$PROJ/$KEY"
```
Only when the user explicitly said delete rather than archive. Deletion is instant and permanent; code still evaluating the key falls through to the SDK default.
