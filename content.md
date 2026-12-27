# After the Order

4,617 market trades reached the exit price. Could one account have sold a single unit?

## What the backtest missed

On September 9, 2025, just 3.969 seconds separated the first and last WLDUSDT perpetual futures trades at or above 1.9270 USDT before our 04:20 UTC review. A price-only simulation credited a sale of 61.78 WLD. Our simulated one-way account was short 13.83 WLD throughout that burst. A sell order restricted to reducing a long had nothing to sell.

| Question | Price alone | Account replay |
|---|---|---|
| Could we close the long? | All 61.78 WLD | Zero available |
| Would an earlier buy fix it? | No time check | At most 24.10 WLD |
| What if the exit never filled? | Retire the long | At 04:20, keeping it targets 24.10 long. Retiring it targets 37.68 short. |

A backtest researcher can track each daily signal separately while an account nets the longs and shorts together. Closing a signal on paper can hide how much new short exposure the next adjustment would require.

## Four experiments you can run

Download the repository and open [the offline replay](prototype/index.html). The four screens use public prices and simulated positions.

**Price replay.** Move the new buy from 00:20 to 00:17:32 UTC. The last 453 qualifying trades now overlap a net long. To cover the whole exit, the search must change at least two assumptions. It moves the clock and omits an earlier short. This diagnoses a historical simulation. A trader cannot undo a past order.

**Partial buy.** We trained a voting rule on the replay. It counts omitted shorts and adds a vote for arriving by a learned time. At 00:16:59 we give two accounts the same 9 WLD buy. Each omits one short. The model calls both full. One has 62.178 WLD net long and the other 61.454. Only the first can cover the 61.779 WLD claim.

We chose 9 WLD to expose this difference. Across 4,564 simulated states there are 993 pairs with identical model inputs and opposite answers. Any yes-or-no classifier using only those inputs must make at least 993 mistakes. Refitting reaches that lower bound. To resolve a pair, check the size of the remaining short.

**Two exits.** If both longs stay open and no earlier sale occurs, both prices qualify at 10:21:09.373. Checking each exit separately counts 48.20 WLD against one 24.10 WLD balance. Assign priority, record a 10 WLD first fill and only 14.10 remain. Missing confirmation pauses the calculation.

**31 markets.** We selected WLD after screening 1,575 signals. At twice the reference price, 13 of 15 first touches had enough inventory in isolation. In a later sample of 420 signals, all four touches had enough. All four came from NEAR. At a lower target of +25%, nine of 98 later touches fell short. This checks the inventory constraint across markets. The voting rule is specific to WLD.

## When should the model defer?

On the original fully filled buy grid, we hid arrival times during training.

| Hidden times | Clock and size errors | Fitted rule errors |
|---|---:|---:|
| Alternate seconds, 4,564 cases | 148 | 2 |
| All of 00:17, 240 cases | 27 | 66 |

With the whole minute hidden, 61 cutoffs fit equally well. Deferring when they disagree avoids errors on the 120 decisions left. It also leaves every timing-sensitive case unanswered. Check the buy timestamp and the net position against the last qualifying trade.

## Limits and credits

An inventory ceiling cannot establish a fill. Check order status, cumulative executions, competing orders and the live position independently. The simulation omits queue priority, rounding, latency, fees and slippage. It estimates no returns or future accuracy.

[Evidence and credits](facts.md) covers Binance Vision, the evaluation windows, methods, tools and data license. The [run guide](README.md) includes reproducible checks. This is an educational simulation without account access or trading advice.
