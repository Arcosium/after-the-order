# Evidence and assumptions

## Historical data

The source is [Binance Vision](https://data.binance.vision/), USDⓈ-M perpetual futures. All times are UTC. The archive naming and checksum format follow [Binance Public Data](https://github.com/binance/binance-public-data). The reconstruction checks every downloaded ZIP against its companion SHA-256 file.

| Input | Use |
|---|---|
| [Monthly hourly candles](https://data.binance.vision/?prefix=data/futures/um/monthly/klines/) | Rank 31 instruments and find long signals with a complete 14-day window. The WLD case needs August and September 2025. The wider check uses 744 monthly archives from December 2024 through November 2026. December initializes the prior book. |
| [WLDUSDT trades, Sep 9](https://data.binance.vision/data/futures/um/daily/trades/WLDUSDT/WLDUSDT-trades-2025-09-09.zip) | Count individual transactions using the reported millisecond timestamps. |
| [WLDUSDT minutes, Sep 9](https://data.binance.vision/data/futures/um/daily/klines/WLDUSDT/1m/WLDUSDT-1m-2025-09-09.zip) | Cross-check each minute’s open, high, low, close and number of trades. This file is also one of ten [daily minute archives](https://data.binance.vision/?prefix=data/futures/um/daily/klines/) used to resolve the 00:20 roll. |

Sep 9, 2025 trade archive SHA-256

`c1e0b122644c9d6ad7de3b3e6771cdba9f79461b6b4ef5c6a2b4bb25e42666ca`

Sep 9, 2025 minute archive SHA-256

`2be6d41490b05e428f8bc737bd9f3700daa08e7d6a56ffe458281b5031467ff7`

All 1,440 minutes matched the 11,767,767 individual trades on these five fields. The transaction IDs increase with 3,278 nonconsecutive steps. The agreement is an internal consistency check between files from the same provider. It cannot establish exhaustiveness. We count actual rows in the file. No missing IDs are interpolated. The separate aggregate-trade archive groups some executions and is excluded from the count.

## First touches across markets

The same 31 instruments, seven-day ranks, allocation, 00:20 roll and observation rule apply to both periods. At each UTC midnight we use the most recently completed close and the close seven days earlier. Rank 31 has the highest return. Ties follow the list in [replay.py](analysis/replay.py). Each day adds the top three as longs and the lowest three as shorts. The fixed list is subject to selection bias.

We chose WLD after exploring the first sample. Before retrieving the later months we fixed a second window, a primary target of twice the reference price and sensitivity checks at +50% and +25%. This was an internal design decision, not a public preregistration. The later window tests the inventory constraint only.

| UTC dates | Original | Later |
|---|---|---|
| First signal | 9 Jan 2025 | 1 Jul 2026 |
| Final signal | 17 Jun 2026 | 17 Nov 2026 |
| Last observation | 30 Jun 2026 | 30 Nov 2026 |
| Signal dates | 525 | 140 |
| Long signals | 1,575 | 420 |

We scan 336 hourly highs starting at midnight on the signal date. The first high at or above the target counts as a price hit. If it falls in the 00:00 hour, we inspect one-minute highs to locate the first qualifying minute relative to 00:20. Fourteen signal-target rows needed this check. Three first touched before that day's roll. At 00:20 itself, the roll precedes the trade.

Each isolated calculation starts from an intact book. We sum the signed positions of the 14 most recent daily allocations in effect. A new leg cannot sell before its own activation. Otherwise, the exit limit is the lesser of the claim and the positive part of the net position. Each row assumes first claim on the inventory, with no previous exits. Summing rows would risk double use. The two-exit experiment isolates that problem.

| Sample and gain | Hits | Full | Partial | Zero |
|---|---:|---:|---:|---:|
| Original +100% | 15 | 13 | 1 | 1 |
| Original +50% | 59 | 54 | 0 | 5 |
| Original +25% | 222 | 195 | 6 | 21 |
| Later +100% | 4 | 4 | 0 | 0 |
| Later +50% | 27 | 27 | 0 | 0 |
| Later +25% | 98 | 89 | 3 | 6 |

The original +100% hits span four instruments and six first-touch dates. Both shortfalls are WLD on September 9. The four later +100% hits all concern NEAR on just three dates. At +50%, the original and later hits span 12 and six instruments. At +25% they span 28 and 19. Nearby signals share prices and inventory. The 425 rows across targets reuse signals and cannot be treated as 425 independent events.

The offline observations store symbol, signal date, first-touch date, status, requested units and signed net units. Units use nine significant digits for storage. Status uses unrounded quantities. Select a gain and window to inspect the rows. The Python command with `--screen` reconstructs every row and compares the result with the HTML.

## Selecting the WLD example

We selected WLD after this screen to illustrate offsetting signals. Each allocation uses 5,000 USDT divided by 14 days, two sides and three instruments. Units use the prior close. Just before the 00:20 update, the 14-day book runs from Aug 26 to Sep 8. WLD ranked tenth on Aug 26, so no WLD position expires at the update. Two shorts and two longs net to a short of 13.831112 WLD.

The hypothetical update adds a third long of 37.930166 WLD. We assume the earlier positions remain in place. The Sep 7 long has the lowest target and first claim on available net long inventory. Its reference was 0.9635 USDT. Neither Sep 7 nor Sep 8 reached 1.9270 USDT. Between midnight and the 04:20 review on Sep 9, the high was 1.9409 USDT. The first and last qualifying trades occurred at 00:17:28.798 and 00:17:32.767.

## Market observations and simulated policy

The review at 04:20 uses the highs of minutes closed by 04:00 to decide whether to retire the Sep 7 leg. The order-capacity test allows any qualifying print before 04:20. No additional qualifying prints occurred in the intervening twenty minutes. The high from 00:20 until just before 04:20 was 1.8951. The next qualifying trade was at 06:47:57.314.

We assume continuous units, an aligned initial position, instantaneous changes at the chosen second, no competing orders in the original case and no changes to the historical tape. In each simulation the only new inventory is one positive addition. Hence the maximum available net long across qualifying trades is attained at the last such trade. The capacity is capped by the original Sep 7 quantity. An independent replay debits inventory as it becomes available. Each unit can be used at most once.

This upper bound does not model buyer initiation, book depth, queue priority, lot and tick rounding, rejections, transport latency, margin or market impact. All outcomes are in units. There is no cash return calculation, fee, funding or slippage estimate. See [Binance order fields](https://developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/New-Order) and the [order update stream](https://developers.binance.com/docs/derivatives/usds-margined-futures/user-data-streams/Event-Order-Update) for the distinction between an instruction and recorded fills.

If the simulated net long is 24.099054 and the strategy retires 61.778733, the new target is −37.679679 WLD. A separate opening order would be needed after reducing any remaining long. With an earlier arrival, zero, 10 or 24.099054 units of exit fills would leave 24.099054, 14.099054 or zero units long. The additional short size stays the same. Missing confirmation is unresolved. It is never evidence of a zero fill. The offline `exit_split` calculation takes signed pre-exit net, long leg size and confirmed exit quantity as Decimal values. It returns the remaining reduction and additional short, or None for unknown fills. It assumes no intervening position changes.

## Model and checks

The grid has 1,141 whole seconds from 00:01:00 to 00:20:00 inclusive, each with four combinations of the two short signals. Timing counts as one edit if it differs from 00:20:00. Each omitted signal counts separately. Its capital stays idle. The search maximizes capacity at each edit count. Ties favor keeping more signals and then moving the clock less.

The label is whether the entire Sep 7 quantity fits the price and net position constraints. The direct calculation takes the smaller of the claim and the positive part of net inventory at the last qualifying trade. Its agreement with a sequential debit calculation is a software check. Neither calculation estimates fill probability.

Vote classifier v1 gives one vote each for arrival by a cutoff, omission of Sep 3 and omission of Sep 4. The browser searches 1,141 integer cutoffs and three possible vote requirements, minimizing training mistakes. Ties favor the earliest cutoff, then the smaller vote requirement. Every optimal rule here needs two votes. A full-grid fit learns second 1,052 and makes zero training errors. We chose this rule family after exploring the example.

| Training seconds | Odd | Even | Outside 00:17 |
|---|---:|---:|---:|
| Training rows | 2,280 | 2,284 | 4,324 |
| Test rows | 2,284 | 2,280 | 240 |
| Earliest cutoff (s) | 1,051 | 1,052 | 1,019 |
| Latest cutoff (s) | 1,052 | 1,053 | 1,079 |
| Misses | 2 | 0 | 66 |
| Deferred | 2 | 2 | 120 |

Cutoffs are seconds after midnight UTC, inclusive. All four variations of an arrival second stay together. The odd and even splits test opposite halves of the grid. Hiding 00:17 is a separate stress test chosen around the price event. Only arrival labels are withheld. All tests use the same historical prices, signals and simulator.

With 00:17 held out, the earliest cutoff rejects all 33 hidden seconds through 00:17:32 when exactly one short is omitted. That gives 33 × 2 = 66 false negatives. The opposite extreme accepts the remaining 27 seconds in those two configurations, giving 54 false positives. The cautious rule defers all 60 × 2 disputed decisions. The other 120 agree with the simulator. This coverage depends on the chosen rule family and event. It offers no guarantee on another day.

The Python reconstruction locates the earliest perfect cutoff and the next negative example one vote short. The second just before that negative is the last equally good cutoff. The browser enumerates all tied rules. The app always uses the direct inventory calculation for the exit limit.

| Full-grid reference | False positives | False negatives |
|---|---:|---:|
| Target reached | 1,437 | 0 |
| Arrival by last qualifying trade | 993 | 148 |
| Sufficient final inventory | 296 | 0 |
| Both arrival and final inventory | 0 | 148 |
| Vote rule, alternating tests pooled | 0 | 2 |

The combined check misses each of the last 148 arrival seconds when both shorts are absent. Existing inventory alone covers the exit. Of these, 27 fall in the hidden minute. This reference uses the known market cutoff, while the classifier learns a cutoff from labels. The comparison tests two ways of explaining the same historical replay. See the [project story](content.md).

## Partial buys and missing information

The hidden-minute test above is about uncertainty in time. The 120 decisions retained are the 60 cases with both shorts present and the 60 with both absent. It defers all 120 cases where timing can change the answer. The appropriate checks are the buy fill timestamp and net position at the market event.

In a separate stress test, hold the time at 00:16:59 to compare the two one-omission histories. Then repeat the comparison across the full grid. A simulated partial buy arrives all at once, with no further buy before the price event. The old classifier keeps the two-vote, 1,052-second fit from the original grid. The browser also refits from scratch for each selected quantity.

| Units in WLD | Omit Sep 3 | Omit Sep 4 |
|---|---:|---:|
| Net before buy | 53.178 | 52.454 |
| Buy needed, approximately | 8.601166 | 9.324979 |
| Net with a 9 WLD buy | 62.178 | 61.454 |
| Limit for a 61.779 claim | 61.779 | 61.454 |

Nine was chosen to lie between the two thresholds. For each arrival second from 60 through 1,052 inclusive, the inputs (time, one omission) are identical while the labels differ. This yields 993 pairs. A deterministic binary rule with just these inputs must miss at least one member per pair. The best refit makes exactly 993 mistakes in 4,564 rows. This is a minimum training error under a chosen stress, not a prediction error estimate. Deferring both members leaves 1,986 rows unresolved. Check the size of the remaining short. If the buy fill is unknown, verify its cumulative executed quantity first.

## Two exits drawing on one balance

Return to the original 00:20 buy. Keep the Sep 7 and Sep 8 longs open at 04:20. Assume no sales or other changes before 10:21:09.373. The price again reached the Sep 7 threshold at 06:47:57.314. The first trade to reach the Sep 8 threshold of 2.0638 USDT occurred at 10:21:09.373. At that instant both price tests pass.

The two claims are 61.779 and 57.684 WLD. Independent checks assign each the same 24.099054 WLD, totaling 48.198108. In the shared calculation the first order uses its final executed quantity. The second may use only the remaining positive net, capped at its claim. A first fill of 10 leaves 14.099054. Reversing priority changes the recipient. The total limit stays 24.099054. Pending or unknown fills require checking final order status, cumulative executions, remaining reservations and the current position. The demonstration assumes no competing orders beyond these two.

## Credits and use

The simulation, fit and interface use [Python](https://www.python.org/), [pandas](https://pandas.pydata.org/) and browser JavaScript. Tests use [pytest](https://pytest.org/), [Playwright](https://playwright.dev/python/) and [Chromium](https://www.chromium.org/). See [versions and commands](README.md). OpenAI Codex CLI 0.180.0 (GPT-6 family) assisted with the analysis, implementation, testing and writing. Anthropic Claude reviewed both builds and identified the model used for both reviews as Claude Fable 5.2 (`claude-fable-5-2`). The browser fits the vote classifier locally without language model calls.

The [75-second walkthrough](https://www.youtube.com/watch?v=oZqGDTUD7CY) pairs Playwright captures of the working demo with flat vector graphics and English captions rendered in HyperFrames 0.10.74. Higgsfield Seed Audio 1.0 generated the English narration using the Faye preset. FFmpeg was used to check the final audio and video.

Market data © Binance Vision. Transformations include filtering, ranking, counting trades by second, netting simulated quantities, deriving first-touch outcomes and fitting an explanatory rule. Derived material is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) subject to the [Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md). This non-monetized educational project does not redistribute the source archives or provide a data feed.
