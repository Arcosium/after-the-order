# After the Order

4,617 trades reached a target. A simulated account had zero WLD to sell against its long. Test why, then see two orders compete for the same units.

**[Open the live demo](https://aftertheorder.ai-ve.uk/)** and select **Try 00:17:32**. The exit limit changes from zero to 24.10 WLD. All four experiments run in your browser without an account.

**[Watch the 75-second walkthrough](https://www.youtube.com/watch?v=oZqGDTUD7CY)** with English narration and captions. It follows the same four experiments.

## Run offline

Download and extract the repository ZIP. Open [prototype/index.html](prototype/index.html) locally in a browser with JavaScript enabled. The repository preview shows source code. The downloaded page needs no installation, account, server, API key or network connection. It contains the derived data and fits the models locally.

For optional local HTTP access, run `sh prototype/run.sh` from this directory with Python 3 installed. Visit [the local page](http://127.0.0.1:8981/). Ctrl+C closes the server.

## Four experiments

Each experiment starts with its own assumptions. Changing one leaves the others intact.

1. **Price replay.** At 00:20 the limit is zero. Select **Try 00:17:32** to see 453 trades overlap a 24.10 WLD net long. Move forward one second to lose that overlap. **Find minimum changes** covers 61.78 WLD. **Replay a missed exit** shows where the model fails. Reset, try 00:17:32 and change the exit fill to 10 WLD or Unknown.
2. **Partial buy.** Compare two histories at 00:16:59. At 9 WLD the original model gives both the same answer. Only one can cover the exit. At 10 both can. Try Unknown to see which record to check.
3. **Two exits.** Both targets qualify at 10:21:09.373 UTC. Give either order priority and set its final fill to 10 WLD. The other has 14.10 left. An unknown fill pauses allocation.
4. **31 markets.** Change the price gain and inspect a signal from either period. All four later +100% hits come from NEAR. At +25%, nine of 98 later hits lack sufficient inventory.

[Project story](content.md) · [Data, assumptions and credits](facts.md)

## Rebuild and verify

Only the optional analysis and tests require dependencies. Use CPython 3.11 or later for `hashlib.file_digest`. Tested with CPython 3.12.3 and Chromium 147.0.7727.0. In a fresh Python environment run these shell commands from the repository root.

```sh
python3 -m pip install \
  pandas==2.3.3 pytest==9.0.3 \
  playwright==1.59.0
python3 -m playwright install chromium
python3 -m pytest -q analysis
cache=~/.cache/after-the-order
python3 analysis/replay.py "$cache"
python3 analysis/replay.py "$cache" \
  --screen
```

The tests use local Chromium. The reconstruction downloads ZIPs and SHA-256 checksums from Binance Vision. The WLD case uses 64 archives (103 MiB). The full check uses 755 unique archives (126 MiB) in total. The first run makes many requests, up to four at once. A verified cache works offline. A failed checksum or assertion calls for inspecting the source before relying on the result. The analysis never rewrites the page.

| Check | Expected result |
|---|---|
| Original exit | 0 of 61.78 WLD |
| Minimum edits | 2, with 1,987 successful pairs of edits |
| Alternate seconds | 2 errors in 4,564 trials |
| Hidden minute | 66 errors in 240 trials before deferral |
| Buy of 9 WLD | 993 conflicting pairs |
| Two orders | 48.20 WLD counted separately, 24.10 shared |
| Both periods | 425 signal and target records match the page |

The original grid tests the browser against a sequential allocation to within 1e-10 WLD. Python uses Decimal for units. JavaScript computes the replay before rounding for display. Market observations store nine significant digits and the classification made before rounding. The page cannot send orders or verify real fills.
