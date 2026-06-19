# Credits / 机时 / 积分 accounting

On this platform "机时" == "积分" (integral / points) == real money. **Every real-hardware
submission spends credits.** Getting this right is a hard requirement, not a nicety.

## The core rule: accumulate spend per task — do NOT poll the balance

> **You cannot read the balance for real-time accounting — it lags by hours.** The only
> trustworthy, real-time number is the **per-task charge**, keyed by `experimentTaskId`, in
> the integral-change record. So the discipline is:
>
> **Track consumption by adding up each task's cost as you go, then reconcile against the
> change record. Never infer "how much is left" from the balance endpoint mid-session.**

The cqlib SDK (`GuoDunPlatform` / `ezQgd`) has **no** credit API at all. Credits live in a
separate web service, `/api-user`, which accepts the *same* OAuth Bearer token as the SDK.

## Cost model

Per circuit (one entry in a batch), approximately:

```
cost_per_circuit ≈ 0.01 × shots + (gate-count term)
```

- A shallow-circuit estimate that holds for small circuits:
  `cost ≈ n_circuits × (0.01 × shots + 0.02)`.
- **Depth matters.** The per-circuit constant grows with gate count for deep circuits — the
  shallow `+0.02` term badly underestimates long sequences (e.g. deep interleaved-RB
  circuits can cost an order of magnitude more per circuit). **Do not apply the shallow
  constant to deep circuits.** Estimate from a cheap smoke batch, then extrapolate.
- IRB (`run_*_irb`) submits many circuits at once — it is among the most expensive ops.

Always present an estimate (circuits × shots × per-circuit cost) and get explicit
authorization before submitting. State exactly what was uploaded after the fact.

## Real-time truth: the integral-change record

Endpoint: `GET /api-user/integral/change/record/page?page=&limit=&IntegralChangeType=&beginTime=&endTime=`.
Each row has:
- `integralChangeType`: `1` = credit added, `2` = **deducted** (a charge)
- `integralChangeValue`: the amount
- `integralChangeBalance`: balance *after* this change
- `experimentTaskId`: links the charge to a specific experiment → **traceable per task**

This is the authoritative, real-time per-task cost. Match `experimentTaskId` from your
`query_experiment` result to its charge here.

## Balance endpoint (lagging — for end-of-session sanity only)

`GET /api-user/member/equity` → `data.residualIntegral` (available credits). The
`/api-user/members/findMemberUserInfo/<id>` `residualIntegral` field may return null; use
`equity`. **This number trails real spend by hours — never use it for in-session
accounting.**

## Auth for the credit endpoints

1. `POST /api-uaa/oauth/token` with header `Authorization: Basic d2ViQXBwOndlYkFwcA==`
   (base64 of the public web client id `webApp:webApp`) and body
   `grant_type=openId&openId=<login_key>&account_type=member` → `access_token`.
2. Send credit calls with `Authorization: Bearer <token>` **and** `basicToken: <token>`.
3. If behind a proxy, force a direct connection (`requests` session `trust_env=False`, or
   `curl --noproxy '*'`). Credentials: read from the `QCTEK_KEY` environment variable — never
   hard-code or commit a key.

## Suggested workflow tooling

The SDK ships none of this, so wrap it yourself (a thin module is enough):
- `expected_cost(n_circuits, shots)` — the formula estimate above.
- `fetch_charges(task_ids)` — poll the change-record endpoint until each `experimentTaskId`'s
  charge appears (the real-time truth; explicitly avoid the lagging balance).
- `verify_batch_cost(task_ids, n_circuits, shots)` — three-way reconcile (formula vs actual);
  flag a mismatch → **stop and investigate**.
- A running ledger you append every batch to, so the session total is always current.

## Workflow checklist for any paid run

1. Validate QCIS (`qcis_check_regular`) and simulate locally — free.
2. Estimate cost; **confirm scope + authorization with the user.**
3. Smoke batch (cheap) → analysis gate → full batch (serial, one batch at a time).
4. After each batch: fetch/verify charges per `experimentTaskId`, add to the running tally,
   write the ledger.
5. State exactly what was uploaded/submitted and the cost.
