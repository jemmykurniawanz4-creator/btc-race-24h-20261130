# BTC Race Bot — Dip-Recovery Ride

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/jemmykurniawanz4-creator/btc-race-24h-20261130/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/jemmykurniawanz4-creator/btc-race-24h-20261130/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

An entry for the make.fun bounty [Race a BTC trading bot live for 24 hours](https://make.fun/bounty/btc-race-24h-20261130-0200).

The bot trades Coinbase Wrapped BTC (cbBTC) against USDC, one 1-minute bar at a time, with $1,000 of paper money. On this competition's frozen 24-hour dev window the market ends almost flat (+0.17%) but swings 4.6% peak to trough, and every frequently-trading baseline loses money to chop and costs — so the bot trades rarely and only on strong evidence.

- **Wait for a crash:** stays flat until the 30-bar return falls to −120 bps, a roughly 3.5-sigma 30-minute drop.
- **Buy the recovery, not the knife:** enters with 99.5% of cash only once the 5-bar return is at least +15 bps while the 30-bar return has climbed back above −120 bps.
- **Ride with a trailing stop:** 120 bps from the position's peak close, tightening to 60 bps once the position is up 150 bps from entry — wide enough to survive ordinary pullbacks, tight enough to bank a strong rally before a late-window reversal gives it back.
- **Quiet-day fallback:** if no trade has filled by bar 1200, the arm threshold drops to −60 bps so the entry can still reach the 1-trade guardrail.
- After a sell it re-arms on any fresh crash. It never exits on the 30-bar return while holding — the crash stays inside the 30-bar lookback after entry, so that rule would sell into the recovery.

## Layout

- `main.py` — the bot (Python 3.13, standard library only, deterministic).
- `vendor/makefun_bars.py` — the kit's protocol shim, copied unchanged.
- `LICENSE` — MIT.

## License

MIT — see `LICENSE`.
