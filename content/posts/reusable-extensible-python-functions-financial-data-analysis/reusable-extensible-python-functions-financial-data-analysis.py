# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.7
#   kernelspec:
#     display_name: jaredszajkowski-github-io (3.14.10)
#     language: python
#     name: python3
# ---

# %% [markdown]
# ## Post Updates

# %% [markdown]
# Update 11/23/2026: Added `cboe_pull_futures_data`, `cboe_pull_index_data`, and `cboe_process_data` to download VIX futures contract and Cboe index history, covered in the [data pipelining with Cboe](/posts/data-pipelining-with-cboe/) post.

# %% [markdown]
# Update 11/11/2026: Added `plot_heatmap`, the function behind the heatmaps in the asset class return correlations and predictive power of moving averages posts. Added `ar_implied_vol_pull_data`, `backtest_dca_hedged_strategy`, `black_scholes_put`, `interpolate_put_vol`, and `plot_bar`, the functions behind the put hedging strategy in the dollar cost averaging post. Merged `polygon_fetch_full_history` and `polygon_pull_data` into `polygon_pull_equity_data`, which now also adds dividend-adjusted `adj_open`, `adj_high`, `adj_low`, `adj_close`, and `adj_vwap` columns, replaced `polygon_month_end` and `polygon_quarter_end` with `resample_period_end`, and added `polygon_pull_futures_data`, `polygon_pull_index_data`, and `polygon_pull_options_data` to pull futures, index, and options data. Added `fred_pull_treasuries` to download daily Treasury constant maturity yields from FRED.

# %% [markdown]
# Update 11/1/2026: Added `backtest_dca_strategy` and `calc_money_weighted_return`, the functions behind the dollar cost averaging post.

# %% [markdown]
# Update 10/31/2026: Added `add_rsi_ma_bb`, `analyze_trades`, `backtest_rsi_multi_asset_strategy`, `calculate_rsi`, `compute_daily_performance`, `create_signals`, `filter_top_percent`, `load_crypto_data`, `plot_iteration_results`, and `plot_multi_asset_equity_and_drawdown`, the functions behind the trend following and RSI crypto strategy posts.

# %% [markdown]
# ## Introduction

# %% [markdown]
# This post intends to provide the code for all of the python functions that I use in my analysis. The goal here is that when writing another post I will simply be able to link to the functions below as opposed to providing the function code in each post.

# %% [markdown]
# ## Python Imports

# %%
import os
import re
import sys
import warnings

from IPython.display import Markdown, display
from pathlib import Path

src_directory = str(Path.cwd().parents[2] / "src")
if src_directory not in sys.path:
    sys.path.append(src_directory)

from settings import config

SOURCE_DIR = config("SOURCE_DIR")


# %% [markdown]
# ## Function Index

# %% [markdown]
# * [add_rsi_ma_bb](/posts/reusable-extensible-python-functions-financial-data-analysis/#add_rsi_ma_bb): Add RSI, moving averages, and Bollinger Bands for each crypto asset.
# * [analyze_trades](/posts/reusable-extensible-python-functions-financial-data-analysis/#analyze_trades): Summarize a set of trades: win rate, returns, PnL, and maximum drawdown.
# * [ar_implied_vol_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#ar_implied_vol_pull_data): Extract one implied volatility surface from a Nasdaq Data Link AR bulk download (the IVM or IVS tables) and export it.
# * [backtest_dca_hedged_strategy](/posts/reusable-extensible-python-functions-financial-data-analysis/#backtest_dca_hedged_strategy): Backtest dollar cost averaging into a single fund while holding a rolling position in long dated puts on the fund as a hedge.
# * [backtest_dca_strategy](/posts/reusable-extensible-python-functions-financial-data-analysis/#backtest_dca_strategy): Backtest dollar cost averaging into a single fund, optionally only buying while the fund is in a drawdown.
# * [backtest_rsi_multi_asset_strategy](/posts/reusable-extensible-python-functions-financial-data-analysis/#backtest_rsi_multi_asset_strategy): Backtest an RSI entry strategy across one or more assets, with limit or market entries, a trailing stop exit, and trading fees.
# * [backtest_target_weight_portfolio](/posts/reusable-extensible-python-functions-financial-data-analysis/#backtest_target_weight_portfolio): Backtest a portfolio that periodically rebalances toward a set of target weights.
# * [bb_clean_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#bb_clean_data): Takes an Excel export from Bloomberg, removes the miscellaneous headings/rows, and returns a DataFrame.
# * [black_scholes_put](/posts/reusable-extensible-python-functions-financial-data-analysis/#black_scholes_put): Price a European put with the Black-Scholes model, including a continuous dividend yield.
# * [build_index](/posts/reusable-extensible-python-functions-financial-data-analysis/#build_index): Reads the `index_temp.md` markdown file, inserts the markdown dependencies where indicated, and then saves the file as `index.md`.
# * [calc_fed_cycle_asset_performance](/posts/reusable-extensible-python-functions-financial-data-analysis/#calc_fed_cycle_asset_performance): Calculates metrics for an asset based on a specified Fed tightening/easing cycle.
# * [calc_money_weighted_return](/posts/reusable-extensible-python-functions-financial-data-analysis/#calc_money_weighted_return): Calculate the annualized money weighted return (IRR) of a series of deposits.
# * [calc_vix_trade_pnl](/posts/reusable-extensible-python-functions-financial-data-analysis/#calc_vix_trade_pnl): Calculates the profit/loss from VIX options trades.
# * [calculate_rsi](/posts/reusable-extensible-python-functions-financial-data-analysis/#calculate_rsi): Calculate the Relative Strength Index for a price series using Wilder's smoothing.
# * [cboe_process_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_process_data): Run the Cboe futures and index pulls for the configured futures roots and index symbols.
# * [cboe_pull_futures_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_pull_futures_data): Download the daily history CSV for each contract of a Cboe futures root, from 2013 onward and from the pre-2013 archive.
# * [cboe_pull_index_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_pull_index_data): Download the full daily history CSV for each Cboe index.
# * [coinbase_fetch_available_products](/posts/reusable-extensible-python-functions-financial-data-analysis/#coinbase_fetch_available_products): Fetch available products from Coinbase Exchange API.
# * [coinbase_fetch_full_history](/posts/reusable-extensible-python-functions-financial-data-analysis/#coinbase_fetch_full_history): Fetch full historical data for a given product from Coinbase Exchange API.
# * [coinbase_fetch_historical_candles](/posts/reusable-extensible-python-functions-financial-data-analysis/#coinbase_fetch_historical_candles): Fetch historical candle data for a given product from Coinbase Exchange API.
# * [coinbase_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#coinbase_pull_data): Update existing record or pull full historical data for a given product from Coinbase Exchange API.
# * [compute_daily_performance](/posts/reusable-extensible-python-functions-financial-data-analysis/#compute_daily_performance): Build the daily equity, cash, position, return, and drawdown series from a set of trades.
# * [create_ma_trend_signals](/posts/reusable-extensible-python-functions-financial-data-analysis/#create_ma_trend_signals): Generate multi-asset trend following target weights from a grid of moving averages.
# * [create_signals](/posts/reusable-extensible-python-functions-financial-data-analysis/#create_signals): Generate entry signals combining RSI, an optional moving average filter, and optional Bollinger Bands.
# * [df_info](/posts/reusable-extensible-python-functions-financial-data-analysis/#df_info): A simple function to display the information about a DataFrame and the first five rows and last five rows.
# * [df_info_markdown](/posts/reusable-extensible-python-functions-financial-data-analysis/#df_info_markdown): Similar to the `df_info` function above, except that it coverts the output to markdown.
# * [export_track_md_deps](/posts/reusable-extensible-python-functions-financial-data-analysis/#export_track_md_deps): Exports various text outputs to markdown files, which are included in the `index.md` file created when building the site with Hugo.
# * [filter_top_percent](/posts/reusable-extensible-python-functions-financial-data-analysis/#filter_top_percent): Filter a DataFrame to the rows in the top X% for one or more columns.
# * [fred_pull_treasuries](/posts/reusable-extensible-python-functions-financial-data-analysis/#fred_pull_treasuries): Download daily Treasury constant maturity yields from FRED, combine them into a single DataFrame, and export it.
# * [interpolate_put_vol](/posts/reusable-extensible-python-functions-financial-data-analysis/#interpolate_put_vol): Interpolate the implied volatility of a put at a given strike and time to expiry from a volatility surface quoted by delta.
# * [load_crypto_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_crypto_data): Load minute-level data for one or more crypto assets from Coinbase and merge it into a single DataFrame.
# * [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
# * [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
# * [plot_bar](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_bar): Plot a bar chart from a DataFrame for a specified date range and columns.
# * [plot_bar_returns_ffr_change](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_bar_returns_ffr_change): Plot the bar chart of the cumulative or annualized returns for the asset class along with the change in the Fed Funds Rate.
# * [plot_heatmap](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_heatmap): Plot a heatmap from a DataFrame, such as a correlation matrix, with annotated cells and a configurable color scale.
# * [plot_histogram](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_histogram): Plot the histogram of a data set from a DataFrame.
# * [plot_iteration_results](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_iteration_results): Plot the distribution of backtest parameter sweep results, and the MAR ratio against each parameter and statistic.
# * [plot_multi_asset_equity_and_drawdown](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_multi_asset_equity_and_drawdown): Plot equity, cumulative return, drawdown, and each asset's price history with trades.
# * [plot_scatter](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_scatter): Plot the data from a DataFrame for a specified date range and columns.
# * [plot_scatter_regression_ffr_vs_returns](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_scatter_regression_ffr_vs_returns): Plot a scatter plot of annualized returns vs annualized change in Fed Funds Rate, with a regression line and annotations for each policy cycle.
# * [plot_stats](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_stats): Generate a scatter plot for the mean OHLC prices.
# * [plot_time_series](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_time_series): Plot the time series data from a DataFrame for a specified date range and columns.
# * [plot_vix_with_trades](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_vix_with_trades): Plot the VIX daily high and low prices, along with the VIX spikes, and trades.
# * [polygon_fetch_ticker_details](/posts/reusable-extensible-python-functions-financial-data-analysis/#polygon_fetch_ticker_details): Fetch detailed information for a given product from Polygon API.
# * [polygon_pull_equity_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#polygon_pull_equity_data): Read existing data file, download price data from Polygon, apply dividend adjustment factors, and export data.
# * [polygon_pull_futures_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#polygon_pull_futures_data): Read existing data file, download futures contract price data from Polygon, and export data.
# * [polygon_pull_index_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#polygon_pull_index_data): Read existing data file, download index level data from Polygon, and export data.
# * [polygon_pull_options_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#polygon_pull_options_data): Read existing data file, download aggregate price data for a single option contract from Polygon, and export data.
# * [resample_period_end](/posts/reusable-extensible-python-functions-financial-data-analysis/#resample_period_end): Read daily data from an existing pickle file and export month-end or quarter-end close prices, including dividend-adjusted close prices if present.
# * [run_regression](/posts/reusable-extensible-python-functions-financial-data-analysis/#run_regression): Run a regression using a variety of different methods and return the results.
# * [strategy_harry_brown_perm_port](/posts/reusable-extensible-python-functions-financial-data-analysis/#strategy_harry_brown_perm_port): Execute the strategy for the Harry Brown permanent portfolio.
# * [summary_stats](/posts/reusable-extensible-python-functions-financial-data-analysis/#summary_stats): Generate summary statistics for a series of returns.
# * [trend_following_strategy](/posts/reusable-extensible-python-functions-financial-data-analysis/#trend_following_strategy): A class that runs the full multi-asset trend following pipeline, from data to charts, using `yf_pull_data`, `load_data`, `create_ma_trend_signals`, `backtest_target_weight_portfolio`, `summary_stats`, and `plot_time_series`.
# * [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.

# %% [markdown]
# ## Python Functions

# %% tags=["remove_input"]
def display_source(module_name: str) -> None:
    """Render the full contents of src/<module_name>.py as a python code block."""
    code = (Path(SOURCE_DIR) / f"{module_name}.py").read_text().strip()
    # Use a fence longer than any backtick run inside the source
    longest = max((len(run) for run in re.findall(r"`+", code)), default=0)
    fence = "`" * max(3, longest + 1)
    display(Markdown(f"{fence}python\n{code}\n{fence}"))

# %% [markdown]
# ### add_rsi_ma_bb

# %% tags=["remove_input"]
display_source("add_rsi_ma_bb")

# %% [markdown]
# ### analyze_trades

# %% tags=["remove_input"]
display_source("analyze_trades")

# %% [markdown]
# ### ar_implied_vol_pull_data

# %% tags=["remove_input"]
display_source("ar_implied_vol_pull_data")

# %% [markdown]
# ### backtest_dca_hedged_strategy

# %% tags=["remove_input"]
display_source("backtest_dca_hedged_strategy")

# %% [markdown]
# ### backtest_dca_strategy

# %% tags=["remove_input"]
display_source("backtest_dca_strategy")

# %% [markdown]
# ### backtest_rsi_multi_asset_strategy

# %% tags=["remove_input"]
display_source("backtest_rsi_multi_asset_strategy")

# %% [markdown]
# ### backtest_target_weight_portfolio

# %% tags=["remove_input"]
display_source("backtest_target_weight_portfolio")

# %% [markdown]
# ### bb_clean_data

# %% tags=["remove_input"]
display_source("bb_clean_data")

# %% [markdown]
# ### black_scholes_put

# %% tags=["remove_input"]
display_source("black_scholes_put")

# %% [markdown]
# ### build_index

# %% tags=["remove_input"]
display_source("build_index")

# %% [markdown]
# ### calc_fed_cycle_asset_performance

# %% tags=["remove_input"]
display_source("calc_fed_cycle_asset_performance")

# %% [markdown]
# ### calc_money_weighted_return

# %% tags=["remove_input"]
display_source("calc_money_weighted_return")

# %% [markdown]
# ### calc_vix_trade_pnl

# %% tags=["remove_input"]
display_source("calc_vix_trade_pnl")

# %% [markdown]
# ### calculate_rsi

# %% tags=["remove_input"]
display_source("calculate_rsi")

# %% [markdown]
# ### cboe_process_data

# %% tags=["remove_input"]
display_source("cboe_process_data")

# %% [markdown]
# ### cboe_pull_futures_data

# %% tags=["remove_input"]
display_source("cboe_pull_futures_data")

# %% [markdown]
# ### cboe_pull_index_data

# %% tags=["remove_input"]
display_source("cboe_pull_index_data")

# %% [markdown]
# ### coinbase_fetch_available_products

# %% tags=["remove_input"]
display_source("coinbase_fetch_available_products")

# %% [markdown]
# ### coinbase_fetch_full_history

# %% tags=["remove_input"]
display_source("coinbase_fetch_full_history")

# %% [markdown]
# ### coinbase_fetch_historical_candles

# %% tags=["remove_input"]
display_source("coinbase_fetch_historical_candles")

# %% [markdown]
# ### coinbase_pull_data

# %% tags=["remove_input"]
display_source("coinbase_pull_data")

# %% [markdown]
# ### compute_daily_performance

# %% tags=["remove_input"]
display_source("compute_daily_performance")

# %% [markdown]
# ### create_ma_trend_signals

# %% tags=["remove_input"]
display_source("create_ma_trend_signals")

# %% [markdown]
# ### create_signals

# %% tags=["remove_input"]
display_source("create_signals")

# %% [markdown]
# ### df_info

# %% tags=["remove_input"]
display_source("df_info")

# %% [markdown]
# ### df_info_markdown

# %% tags=["remove_input"]
display_source("df_info_markdown")

# %% [markdown]
# ### export_track_md_deps

# %% tags=["remove_input"]
display_source("export_track_md_deps")

# %% [markdown]
# ### filter_top_percent

# %% tags=["remove_input"]
display_source("filter_top_percent")

# %% [markdown]
# ### fred_pull_treasuries

# %% tags=["remove_input"]
display_source("fred_pull_treasuries")

# %% [markdown]
# ### interpolate_put_vol

# %% tags=["remove_input"]
display_source("interpolate_put_vol")

# %% [markdown]
# ### load_crypto_data

# %% tags=["remove_input"]
display_source("load_crypto_data")

# %% [markdown]
# ### load_data

# %% tags=["remove_input"]
display_source("load_data")

# %% [markdown]
# ### pandas_set_decimal_places

# %% tags=["remove_input"]
display_source("pandas_set_decimal_places")

# %% [markdown]
# ### plot_bar

# %% tags=["remove_input"]
display_source("plot_bar")

# %% [markdown]
# ### plot_bar_returns_ffr_change

# %% tags=["remove_input"]
display_source("plot_bar_returns_ffr_change")

# %% [markdown]
# ### plot_heatmap

# %% tags=["remove_input"]
display_source("plot_heatmap")

# %% [markdown]
# ### plot_histogram

# %% tags=["remove_input"]
display_source("plot_histogram")

# %% [markdown]
# ### plot_iteration_results

# %% tags=["remove_input"]
display_source("plot_iteration_results")

# %% [markdown]
# ### plot_multi_asset_equity_and_drawdown

# %% tags=["remove_input"]
display_source("plot_multi_asset_equity_and_drawdown")

# %% [markdown]
# ### plot_scatter

# %% tags=["remove_input"]
display_source("plot_scatter")

# %% [markdown]
# ### plot_scatter_regression_ffr_vs_returns

# %% tags=["remove_input"]
display_source("plot_scatter_regression_ffr_vs_returns")

# %% [markdown]
# ### plot_stats

# %% tags=["remove_input"]
display_source("plot_stats")

# %% [markdown]
# ### plot_time_series

# %% tags=["remove_input"]
display_source("plot_time_series")

# %% [markdown]
# ### plot_vix_with_trades

# %% tags=["remove_input"]
display_source("plot_vix_with_trades")

# %% [markdown]
# ### polygon_fetch_ticker_details

# %% tags=["remove_input"]
display_source("polygon_fetch_ticker_details")

# %% [markdown]
# ### polygon_pull_equity_data

# %% tags=["remove_input"]
display_source("polygon_pull_equity_data")

# %% [markdown]
# ### polygon_pull_futures_data

# %% tags=["remove_input"]
display_source("polygon_pull_futures_data")

# %% [markdown]
# ### polygon_pull_index_data

# %% tags=["remove_input"]
display_source("polygon_pull_index_data")

# %% [markdown]
# ### polygon_pull_options_data

# %% tags=["remove_input"]
display_source("polygon_pull_options_data")

# %% [markdown]
# ### resample_period_end

# %% tags=["remove_input"]
display_source("resample_period_end")

# %% [markdown]
# ### run_regression

# %% tags=["remove_input"]
display_source("run_regression")

# %% [markdown]
# ### strategy_harry_brown_perm_port

# %% tags=["remove_input"]
display_source("strategy_harry_brown_perm_port")

# %% [markdown]
# ### summary_stats

# %% tags=["remove_input"]
display_source("summary_stats")

# %% [markdown]
# ### trend_following_strategy

# %% tags=["remove_input"]
display_source("trend_following_strategy")

# %% [markdown]
# ### yf_pull_data

# %% tags=["remove_input"]
display_source("yf_pull_data")
