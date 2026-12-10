---
title: Post Ideas
draft: true
build:
  render: never
  list: never
---

# Post Ideas

Backlog of ideas for future posts. This is a working note, not a post: the front matter above keeps Hugo from rendering or listing it.

Compiled 2026-11-12 from a review of `content/posts/` (30 posts, 7 of them drafts) and `src/`.

## Extensions of existing posts

1. **Volatility targeting on leveraged ETFs.** The TLETF replication and the return-dispersion post both show that volatility drag drives outcomes. Test scaling exposure inversely to realized volatility against Glenn's moving-average approach.
2. **Harry Browne Permanent Portfolio: rebalancing rules.** Compare calendar rebalancing with threshold bands, add transaction costs and taxes, and swap in modern substitutes such as TIPS or bitcoin for the gold sleeve.
3. **Risk parity versus the Permanent Portfolio.** Run equal-weight, inverse-volatility and equal-risk-contribution weightings on the same four assets, reusing `backtest_target_weight_portfolio.py`.
4. **Correlations Part 3: regime dependence.** Show how stock-bond correlation flips with inflation regime, linking the correlations series to the Fed policy cycles post.
5. **Asset class performance across the yield curve.** Repeat the Fed-cycle analysis with yield curve inversions and re-steepenings as the regime definition.
6. **VIX signal Part 4: the term structure.** Use VIX/VIX3M contango and backwardation as the signal instead of spike levels, and compare it with the Part 2 signal.
7. **Walk-forward validation of the moving-average results.** Take the "Predictive Power Of Moving Averages" findings and test out-of-sample stability, with a correction for data-snooping across the parameter grid.

## Code in `src/` with no post yet

8. **Pulling Schwab order history with OAuth.** `schwab_oauth.py` and `schwab_order_history.py` exist, along with the callback page task, but there is no write-up.
9. **Money-weighted versus time-weighted returns.** `calc_money_weighted_return.py` is unused in any post, and real Schwab order data would give it a concrete example.
10. **Data Pipelining With Databento.** The third entry after the Coinbase and Polygon posts; the `databento_*` scripts are already written.
11. **Hedging dollar cost averaging with puts.** `backtest_dca_hedged_strategy.py`, `black_scholes_put.py` and `interpolate_put_vol.py` suggest a follow-up to the DCA draft: what does tail protection cost over a full accumulation period?
12. **From backtest to live: a Coinbase trading bot.** Cover `coinbase_trading_bot.py` and the websocket clients, including slippage and fills against the RSI crypto backtest assumptions.
13. **Storing tick data in TimescaleDB.** The install post covers setup only; a follow-up could cover schema design, hypertables, nanosecond timestamps with timestamp9, and query benchmarks.

## Tooling and workflow

14. **Migrating a Python project from pip to uv.** Done for this blog already; it would update the 2024 "Using Python Virtual Environments" post.
15. **Jupytext-paired notebooks for a blog.** Explain why the `.py` is the source, how the hash-based change detection works, and how `extract_python_source.py` keeps code blocks from going stale. A sequel to the 2025 automation post.
16. **Building a split- and dividend-adjusted price series from raw Polygon data.** The `polygon_adjust_*` notebooks are the starting point, with validation against Yahoo Finance total-return data.

## New topics

17. **Replicating a defined outcome ETF with the underlying and put options.** Rebuild a buffer ETF's payoff by holding the underlying and buying puts directly, then compare cost, tracking and outcome-period returns with the packaged fund and its expense ratio. Note that the funds typically pay for the protection by selling an upside call (the cap), so the post should show the payoff with and without it. `polygon_pull_options_data.py`, `black_scholes_put.py` and `interpolate_put_vol.py` are starting points.

### Replicating packaged products

18. **Covered call ETFs versus doing it yourself.** Rebuild a buy-write fund such as QYLD or JEPI from the underlying plus short calls, and measure how much upside the income actually costs over a full cycle.
19. **Replicating a 90/60 "return stacked" fund.** Reproduce NTSX-style exposure with equities plus Treasury futures, then compare tracking and financing cost with the fund.
20. **Replicating a managed futures ETF by regression.** Fit rolling regressions of a fund like DBMF on a handful of futures to infer its positions, and test how well the clone tracks out of sample.
21. **Collaring a concentrated stock position.** Price zero-cost collars on a single stock through time and show what protection costs in forgone upside.

### Options and volatility

22. **The volatility risk premium.** Compare implied volatility with subsequently realized volatility across assets, and test whether systematically selling cash-secured puts captures the gap.
23. **Box spreads as synthetic Treasury bills.** Derive the implied borrowing and lending rate from SPX box spreads and compare it with bill yields and margin rates.

### Portfolio construction and anomalies

24. **Kelly sizing for leveraged exposure.** Estimate the growth-optimal leverage for an index through time and compare it with fixed 2x and 3x funds.
25. **Shannon's demon and the rebalancing premium.** Show when rebalancing between volatile, uncorrelated assets adds return, and when it subtracts, using simulated and real data.
26. **Overnight versus intraday returns.** Split index returns into close-to-open and open-to-close legs and test whether the well-known overnight effect survives costs.
27. **Sequence-of-returns risk and safe withdrawal rates.** Bootstrap retirement paths from historical returns and compare fixed, guardrail and volatility-based withdrawal rules.

### Valuation

28. **Investigating the CAPE ratio and forecasting future returns from valuations.** Look at Shiller's cyclically adjusted P/E: how it is built, how it has moved over time, and how well starting valuations predict subsequent 10-year returns. Check the regression for overlapping-window bias, and test whether the relationship has held up since the 1990s.

Ideas 17, 18, 21, 22 and 23 need historical options chains, so they depend on what `polygon_pull_options_data.py` can reach on the current data plan.

## Existing drafts to finish

Closer to publishable than any new idea above:

- A Multi-Asset Trend Following Model (Parts 1 and 2)
- Optimizing Dollar Cost Averaging
- Combining Trend Following With RSI Using Crypto Data (Parts 1 and 2)
- Predicting Market Direction With Machine Learning
