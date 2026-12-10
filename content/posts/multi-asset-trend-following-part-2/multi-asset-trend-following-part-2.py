# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.8
#   kernelspec:
#     display_name: jaredszajkowski-github-io (3.14.10)
#     language: python
#     name: python3
# ---

# %% [markdown]
# ## Introduction

# %% [markdown]
# In [part 1](/posts/multi-asset-trend-following-part-1/) we built a multi-asset trend following model and ran it across ten ETFs. We found that - at a high level - the model was able to reduce volatility and drawdowns significantly, but that came at the expense of returns.
#
# In this post, we will look to vary the combinations of asset classes, lookback periods, weighting schemes, and leverage to vary the portfolio and analyze the return statistics.

# %% [markdown]
# ## Python Imports

# %%
import pandas as pd
import sys
import warnings

warnings.filterwarnings("ignore")

from IPython.display import Markdown, display
from itertools import count
from pathlib import Path

src_directory = str(Path.cwd().parents[2] / "src")
if src_directory not in sys.path:
    sys.path.append(src_directory)

from settings import config

DATA_DIR = config("DATA_DIR")

# %% [markdown]
# ## Python Functions

# %% [markdown]
# Here are the functions needed for this project:
#
# * [backtest_target_weight_portfolio](/posts/reusable-extensible-python-functions-financial-data-analysis/#backtest_target_weight_portfolio): Backtest a portfolio that periodically rebalances toward a set of target weights.
# * [create_ma_trend_signals](/posts/reusable-extensible-python-functions-financial-data-analysis/#create_ma_trend_signals): Generate multi-asset trend following target weights from a grid of moving averages.
# * [df_info](/posts/reusable-extensible-python-functions-financial-data-analysis/#df_info): Display summary information about a pandas DataFrame.
# * [fred_pull_treasuries](/posts/reusable-extensible-python-functions-financial-data-analysis/#fred_pull_treasuries): Download daily Treasury constant maturity yields from FRED, combine them into a single DataFrame, and export it.
# * [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
# * [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
# * [plot_time_series](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_time_series): Plot the time series data from a DataFrame for a specified date range and columns.
# * [summary_stats](/posts/reusable-extensible-python-functions-financial-data-analysis/#summary_stats): Generate summary statistics for a series of returns.
# * [trend_following_strategy](/posts/reusable-extensible-python-functions-financial-data-analysis/#trend_following_strategy): A class that runs the full multi-asset trend following pipeline, from data to charts, using the functions above.
# * [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.

# %%
from fred_pull_treasuries import fred_pull_treasuries
from pandas_set_decimal_places import pandas_set_decimal_places
from plot_time_series import plot_time_series
from trend_following_strategy import TrendFollowingStrategy

# %%
pandas_set_decimal_places(3)
figure_number = count(1)
table_number = count(1)


# %% [markdown]
# ## Strategy Class

# %% [markdown]
# Every portfolio in this post is built with the `TrendFollowingStrategy` class from part 1, which takes every model parameter in its constructor and runs the full pipeline: pull and combine the data, build the month end frame, find the warm-up start date, generate signals, backtest, and build the buy and hold benchmarks and summary statistics. Writing out each parameter for each portfolio keeps every portfolio fully described by the code that created it.
#
# Two methods handle the parts that are identical for every portfolio: `report_stats()` displays the inception dates, the traded date range, and the summary statistics we care about, and `report_plots()` draws the four charts each section shows.

# %% [markdown]
# ## Data

# %% [markdown]
# ### Cash Rate

# %% [markdown]
# As with part 1, the cash rate is a shared setup rather than a per-portfolio detail. We use the 3 month Treasury constant maturity yield from FRED.

# %%
# Pull the 3 month Treasury bill rate from FRED, already converted to decimal.
# Exports stay off so a single series doesn't overwrite the full yield curve file.
CASH_RATE = fred_pull_treasuries(
    base_directory=DATA_DIR,
    series={"DGS3MO": "3M"},
    source="FRED",
    asset_class="Treasuries",
    excel_export=False,
    pickle_export=False,
    output_confirmation=False,
)["3M"]

print(
    f"Cash rate range: {CASH_RATE.index.min().date()} to {CASH_RATE.index.max().date()}"
)

# %% [markdown]
# ### Portfolios

# %% [markdown]
# We'll start by defining the different portfolios we will analyze.
#
# 1. **Diversified (From Part 1)** — IWV, EFA, EEM, IEF, TLT, LQD, HYG, IAU, IYR, GSG. The original diversified portfolio from part 1 with IWV (Russell 3000) in place of IVV, including equities, government bonds, corporate bonds, gold, real estate, and commodities, providing broad exposure across multiple asset classes. This serves as the baseline for comparison with the other portfolios.
# 2. **S&P 500** — SPY. The S&P 500 index ETF, representing a broad exposure to large-cap U.S. equities. Longest available history among the portfolios considered.
# 3. **All Stock** — IWV, EFA, EEM. The three equity index ETFs from part 1, with the Russell 3000 in place of the S&P 500 and without the bonds, gold, and real estate that were doing the diversification.
# 4. **All Stock 2x** — IWV, EFA, EEM. The all stock portfolio run at 2x leverage, borrowing against the portfolio to increase exposure and potential returns.
# 5. **Leveraged Stock 2x** — SSO, EFO, EET. The same three exposures, with the leverage coming from 2x daily leveraged ETFs instead of borrowing.
# 6. **Leveraged Stock 3x** — UPRO, EURL, EDC. The same idea again with 3x daily leveraged ETFs.
# 7. **Permanent Portfolio** — IWV, AGG, IAU, BIL. Harry Browne's four assets in ETF form, following the [permanent portfolio post](/posts/harry-browne-permanent-portfolio/) with two substitutions. A portfolio explicitly designed to hold up in any environment, with a trend-following overlay.
# 8. **Modified Permanent Portfolio 2x** — IWV, EFA, EEM, AGG, GLD. The permanent portfolio with developed and emerging international equities added and the T-bill sleeve dropped, run at 2x leverage.
# 9. **S&P 500 Sectors** — the Select Sector SPDRs, in three versions: the original nine from 1999, all eleven from 2019, and a combined run that trades the nine from the start and folds in XLRE and XLC as each becomes available. Still an all equity allocation, but diversified by sector.
# 10. **Combined Sectors 2x** — the combined sector run at 2x leverage.
#
# The trend model itself is the same for every portfolio, and only the fund list, the leverage, and (for the combined sectors) the staggered inception change. As in part 1, the moving averages are simple averages of month end closes over 3 to 12 months, the resulting target weights are carried forward onto the daily calendar, and the portfolio is marked daily while rebalancing at each month end.
#
# One other note - each portfolio runs over its own maximum available history rather than over a shared sample. EET and EFO did not exist until mid 2009, EURL not until 2014, and shortening the histories would throw away a significant amount of historical data that can add context to performance.

# %%
# Set global variables
MA_TYPE = "SMA"
MA_LIST = list(range(3, 13))
STARTING_CASH = 10000
CASH_CONTRIB = 0
REBAL_INTERVAL = "ME"
TRANS_COST_PCT = 0.001
BORROW_SPREAD = 0.015

# %% [markdown]
# ## Portfolio 1: Diversified

# %% [markdown]
# ### Funds

# %% [markdown]
# The first portfolio is the portfolio from part 1, with IWV (Russell 3000) in place of IVV (S&P 500):
#
# * **IWV** - iShares Russell 3000 ETF
# * **EFA** - iShares MSCI EAFE ETF
# * **EEM** - iShares MSCI Emerging Markets ETF
# * **IEF** - iShares 7-10 Year Treasury Bond ETF
# * **TLT** - iShares 20+ Year Treasury Bond ETF
# * **LQD** - iShares iBoxx $ Investment Grade Corporate Bond ETF
# * **HYG** - iShares iBoxx $ High Yield Corporate Bond ETF
# * **IAU** - iShares Gold Trust
# * **IYR** - iShares U.S. Real Estate ETF
# * **GSG** - iShares S&P GSCI Commodity-Indexed Trust
#

# %%
# Modify these
label = "Diversified"
leverage = 1.0
fund_list = sorted(
    ["IWV", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "IAU", "IYR", "GSG"]
)
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
diversified = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
diversified.report_stats(table_number)

# %% [markdown]
# ### Discussion

# %% [markdown]
# The trend model compounded at 4.8% against the equal weight portfolio's 5.3%, giving up 0.6 points per year, while cutting volatility from 10.3% to 5.9% and the max drawdown from 32.9% to 7.6%. Sharpe improved from 0.55 to 0.82 and MAR from 0.16 to 0.64.
#
# Apart from IWV replacing IVV, this is the same portfolio covered in part 1, so refer to part 1 for the full discussion. It is generally the baseline that the other portfolios are compared against.

# %% [markdown]
# ### Charts

# %%
diversified.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 2: S&P 500

# %% [markdown]
# ### Funds

# %% [markdown]
# * **SPY** - State Street SPDR S&P 500 ETF Trust

# %%
# Modify these
label = "S&P 500"
leverage = 1.0
fund_list = sorted(["SPY"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
s_and_p = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
s_and_p.report_stats(table_number)

# %% [markdown]
# ### Discussion

# %% [markdown]
# Over nearly 33 years, the model compounded at 9.2% against the index's 10.5%, giving up 1.3 points per year, while reducing volatility from 19% to 12% and the max drawdown from 55% to 20%. Sharpe improved from 0.63 to 0.80 and MAR from 0.19 to 0.46.
#
# This is the most important benchmark in the post, because it has no diversification to hide behind. One fund means $N_t = 1$, so the cap on a single holding is the entire portfolio and the model's only decision is how much of the S&P 500 to own at any moment. Whatever happens here comes down to timing alone, and overall the model works - substantial improvements in risk with a modest sacrifice of return. It is also the longest sample here, starting in January 1994, and as such contains the dot-com bubble, the GFC, and the COVID bear markets. This is useful to remember for context going forward, as we compare to other fund combinations with shorter histories.

# %% [markdown]
# ### Charts

# %%
s_and_p.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 3: All Stock

# %% [markdown]
# ### Funds

# %% [markdown]
# * **IWV** - iShares Russell 3000 ETF
# * **EFA** - iShares MSCI EAFE ETF
# * **EEM** - iShares MSCI Emerging Markets ETF

# %%
# Modify these
label = "All Stock"
leverage = 1.0
fund_list = sorted(["IWV", "EFA", "EEM"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
all_stock = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
all_stock.report_stats(table_number)

# %% [markdown]
# ### Discussion

# %% [markdown]
# Here we introduce geographic diversification, adding developed and emerging markets to the U.S. total market (Russell 3000). The model compounded at 8.1% against the equal weighted basket's 8.5%, a concession of just 0.4 points per year, while reducing volatility from 22% to 12%. Sharpe improved from 0.48 to 0.71, MAR from 0.14 to 0.47, and the max drawdown fell from 60% to 17%.
#
# Despite using a single asset class (equities), we still see meaningful diversification benefits. The three funds don't always trend together, so the model can transition out of one, while holding another, which lets it reduce volatility and drawdowns while maintaining a competitive return. The sample starts in May 2004, so it contains the GFC, COVID, and 2022.
#
# One other point - the US has dominated markets since the Japanese bubble popped in the 1990s. As hard as it is for investors to stomach, it is a prudent decision to diversify geographically, as the dominant market has shifted over time, and the US will likely eventually lose the lead.

# %% [markdown]
# ### Charts

# %%
all_stock.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 4: All Stock (2.0x Leverage)

# %% [markdown]
# ### Funds

# %% [markdown]
# * **IWV** - iShares Russell 3000 ETF
# * **EFA** - iShares MSCI EAFE ETF
# * **EEM** - iShares MSCI Emerging Markets ETF

# %%
# Modify these
label = "All Stock 2x"
leverage = 2.0
fund_list = sorted(["IWV", "EFA", "EEM"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
all_stock_2x = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
all_stock_2x.report_stats(table_number)

# %% [markdown]
# ### Discussion

# %% [markdown]
# For this example, we take the all stock fund set from portfolio #3 and introduce 2x leverage. This improves the compounded return from 8% to nearly 13% per year, a meaningful increase in performance, but it comes at the expense of doubling the volatility from 12.0% to 24%. The max drawdown rises from 17% to 33%, still manageable but certainly worth considering, and Sharpe falls from 0.70 to 0.61. Against unlevered equal weight buy and hold, the leveraged model earns 4 points more per year (12.5% against 8.5%) with slightly higher volatility (24.3% against 22%) and roughly half the drawdown (32.8% against 60%). The ending value is $145,800 against $57,072 for the unlevered model, but the portfolio paid $26,864 in net interest and its transaction costs rose from $1,400 to $5,776, highlighting the additional costs associated with leverage.
#
# The leverage here is applied at the portfolio level. The model only borrows when the signals push the target weights above 100%, so the borrowing happens during strong trends, and on average it was nearly 139% invested. Since the funds themselves are unlevered, there is no daily reset and none of the variance drag that we'll see in the leveraged ETF portfolios next. The cost shows up instead as interest at the 3 month bill rate plus 1.5%, which is why the risk-adjusted numbers slip even as the return rises. The result is a trend model with roughly the volatility of buy and hold, a higher return, and a far smaller drawdown.

# %% [markdown]
# ### Charts

# %%
all_stock_2x.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 5: Leveraged Stock (2x)

# %% [markdown]
# ### Funds

# %% [markdown]
# * **SSO** - ProShares Ultra S&P500
# * **EFO** - ProShares Ultra MSCI EAFE
# * **EET** - ProShares Ultra MSCI Emerging Markets

# %%
# Modify these
label = "Leveraged Stock 2x"
leverage = 1.0
fund_list = sorted(["SSO", "EFO", "EET"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
leveraged_2x = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
leveraged_2x.report_stats(table_number)

# %% [markdown]
# ### Variance Drag

# %% [markdown]
# The idea with using the 2x levered funds (inside of actual leverage in the portfolio) is that trend following *should* reduce the volatility decay that can consume leveraged ETFs. Here we test that idea using the difference between a fund's arithmetic mean return and its geometric return, which is the drag imposed by its own volatility. Here we list both for every series, which shows how much of each one's return was consumed by the path it took to get there.

# %%
lev_stats = leveraged_2x.sum_stats

decay = pd.DataFrame(
    {
        "Arithmetic Mean": lev_stats["Annual Mean Return (Arithmetic)"],
        "CAGR (Geometric)": lev_stats["CAGR (Geometric)"],
        "Volatility": lev_stats["Annualized Volatility"],
    }
)
decay["Variance Drag"] = decay["Arithmetic Mean"] - decay["CAGR (Geometric)"]

display(Markdown(f"Table {next(table_number)}: Leveraged Stock 2x, Variance Drag"))
display(decay)

# %% [markdown]
# ### Discussion

# %% [markdown]
# The variance drag on EET is enormous at 9.2%. It's mean return is 10.8% a year but compounded at only 1.5%, which tells us that its path was highly volatile, with large swings that significantly eroded the final compounded result. EFO lost 7.2% to drag and SSO 3.4%. The trend model is still making an impact, though, by reducing the variance drag from 4.6% for equal weight to 1.6%, a savings of 3.0% per year. The cost is that it gave up 11.4% of arithmetic return to get there (10.0% against 21.4%), so it compounded at 8.4% against equal weight's 16.7% and its Sharpe ratio fell from 0.625 to 0.514. In exchange, the max drawdown was cut roughly in half, from 58.7% to 28.1%, and the MAR ratio edged up from 0.285 to 0.300.
#
# Trend following does what we hoped against variance drag, but the savings is small compared to the return it gives up. Whether that trade is worth it depends on the sample. This portfolio starts in mid 2010 and never sees a long, grinding decline like 2002 or 2008, which is exactly where the model should earn what it gives up the rest of the time. Over a sample that is mostly one long uptrend, standing aside is expensive, as SSO compounding at 23.7% shows. For an investor who cares more about worst-case loss than volatility, the trend version is still the better ride.
#
# One final point here, with regard to black swan events or other market dislocations. During a market sell-off spurred by news or other unexpected event, the levered funds will feel that in a way that none of the other funds do. Rebalancing the portfolio on a monthly basis doesn't help mitigate those situations at all, and the leverage at the fund level only amplifies the volatility experienced by the portfolio.

# %% [markdown]
# ### Charts

# %%
leveraged_2x.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 6: Leveraged Stock (3x)

# %% [markdown]
# ### Funds

# %% [markdown]
# The next portfolio pushes the same idea to 3x daily leverage:
#
# * **UPRO** - ProShares UltraPro S&P500
# * **EURL** - Direxion Daily FTSE Europe Bull 3X Shares
# * **EDC** - Direxion Daily MSCI Emerging Markets Bull 3X Shares
#
# Two compromises are used with list of funds. The first is that there is no 3x EAFE fund. Direxion ran one, DZK, from 2009 until it was delisted in October 2020, which makes it useless for a backtest ending today. EURL is the closest available substitute, but it still differs quite a bit. FTSE Europe excludes Japan and Australia, which are roughly a quarter of EAFE by weight. The developed international sleeve here is therefore a narrower and more concentrated exposure than the EFO sleeve it is meant to parallel.
#
# The second compromise is the sample. EURL launched in January 2014, so after the warm-up this portfolio cannot start until 2015. That is five years later than the 2x portfolio and eleven years later than the all stock portfolio. It does contain two true equity bear markets, COVID in 2020 and the 2022 decline, so it does include market volatility. What it lacks is a *slow* decline, such as the dot-com bubble or GFC, which (as we mentioned in the portfolio #5 discussion) are the episodes where this model attempts to recoup the returns that it gives up the rest of the time.

# %%
# Modify these
label = "Leveraged Stock 3x"
leverage = 1.0
fund_list = sorted(["UPRO", "EURL", "EDC"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
leveraged_3x = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
leveraged_3x.report_stats(table_number)

# %% [markdown]
# ### Variance Drag

# %% [markdown]
# Here we run the same analysis as we did with the 2x portfolio. Variance drag scales with the square of leverage, so the 3x funds should be losing roughly twice as much to the path as the 2x funds did.

# %%
lev3_stats = leveraged_3x.sum_stats

decay_3x = pd.DataFrame(
    {
        "Arithmetic Mean": lev3_stats["Annual Mean Return (Arithmetic)"],
        "CAGR (Geometric)": lev3_stats["CAGR (Geometric)"],
        "Volatility": lev3_stats["Annualized Volatility"],
    }
)
decay_3x["Variance Drag"] = decay_3x["Arithmetic Mean"] - decay_3x["CAGR (Geometric)"]

display(Markdown(f"Table {next(table_number)}: Leveraged Stock 3x, Variance Drag"))
display(decay_3x)

# %% [markdown]
# ### Discussion

# %% [markdown]
# The observations that we made above for the 2x funds are amplified here. EDC loses 20.2% a year to variance drag, turning an arithmetic mean of 16% into a compounded return of -4%, with a max drawdown of 87.0%. EURL loses 15.7% and UPRO 11.7%. The equal weight portfolio's drag is 13.0%, about 2.8 times the 2x portfolio's 4.6%. The trend model cuts its drag to 3.6%, a saving of 9.4% per year, while giving up 14.8% of arithmetic return (12.6% against 27.4%). It compounded at 9.0% against equal weight's 14.4%, and its Sharpe ratio fell from 0.525 to 0.449, but the max drawdown fell from 77.3% to 42.7% and the MAR ratio improved from 0.187 to 0.212.
#
# Interestingly , the model gets more efficient as leverage rises. At 3x it saved 9.4% of drag for 14.8% of forgone return, where at 2x it saved 3.0% for 11.4%. Keep in mind that the two portfolios cover different years and hold a different European fund, so this is a rough comparison.

# %% [markdown]
# ### Charts

# %%
leveraged_3x.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 7: Permanent Portfolio

# %% [markdown]
# ### Funds

# %% [markdown]
# Portfolio #7 is Harry Browne's permanent portfolio in ETF form, following the mapping laid out in the [permanent portfolio post](/posts/harry-browne-permanent-portfolio/) with two substitutions:
#
# * **IWV** — iShares Russell 3000 ETF, for prosperity
# * **AGG** — iShares Core U.S. Aggregate Bond ETF, for deflation
# * **IAU** — iShares Gold Trust, for inflation
# * **BIL** — SPDR Bloomberg 1-3 Month T-Bill ETF, for recession
#
# The first substitution is the equity sleeve, where IWV (the Russell 3000) replaces IVV (the S&P 500) to match the other portfolios in this post and hold the whole U.S. stock market rather than just large caps.
#
# The second substitution is the bond sleeve. Browne's own specification calls for long dated Treasuries, and the permanent portfolio post used IEF, the 7-10 year Treasury fund. AGG is a broader instrument, and includes the whole investment grade U.S. bond market, Treasuries alongside agency, mortgage backed, and corporate debt. It is the more realistic holding for most people, since it is the fund sitting inside many target date and robo allocations, but it is a weaker deflation hedge than long Treasuries on their own.
#
# Browne's design holds 25% in each and rebalances back to those weights, on the reasoning that whatever the economy does, one of the four will be doing well enough to carry the other three. That makes it the interesting case for a different reason than the leveraged funds. If the trend model's value comes from timing, it should help here as much as anywhere. If it comes mostly from diversification, then a portfolio that is already diversified by construction has little left for the model to add, and the overlay will mostly cost return over the long-term.
#
# One small quirk worth flagging with regard to BIL. BIL is a T-bill fund, so its adjusted close rises almost monotonically and it will be above every moving average in the grid nearly all of the time. Its signal will sit near 1.0, which means the model will hold its full 25% allocation to BIL more or less permanently. In effect the portfolio ends up with two cash sleeves, with BIL, held deliberately, and the model's own unallocated remainder held in cash. Both earn approximately the bill rate, so the economics are close to identical, but it does mean the risk assets are capped at 75% of the portfolio before the trend signal has implemented any weightings at all.

# %%
# Modify these
label = "Permanent Portfolio"
leverage = 1.0
fund_list = sorted(["IWV", "AGG", "IAU", "BIL"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
permanent = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
permanent.report_stats(table_number)

# %% [markdown]
# ### Discussion

# %% [markdown]
# The trend version compounded at 5.1% with 4.8% volatility, a 6.9% max drawdown, a Sharpe of 1.052, and a MAR of 0.730, the strongest risk-adjusted numbers in this post. Against equal weight, Sharpe rose from 0.821, MAR rose from 0.425, and the max drawdown improved by 9.8 points from 16.7%. It cost 2.0 points of CAGR, 5.1% against 7.1%. On average, the model was 68.4% invested.
#
# This is the best behaved portfolio (from a risk standpoint) in the post by a wide margin, and a good deal of that is the assets rather than the model. The passive version of the same four funds already had a higher Sharpe and a smaller drawdown than any other benchmark in the post, so Browne's construction, not the moving averages, is why this portfolio excels the way it does. As we mentioned above, given the dual cash allocation, there was also less risk available to remove. The BIL quirk flagged above performed as expected. Its signal sat near 1.0 throughout, so the model held its full 25% allocation in bills almost permanently, and some of the low volatility is that structural cash position rather than active de-risking. That also explains the modest return, since a portfolio holding a quarter in T-bills plus more in model cash is going to struggle to do better. On the measure Browne actually cared about, surviving anything without a catastrophic loss, a 6.9% max drawdown across a sample containing the financial crisis, 2020, and 2022 is a remarkable number.

# %% [markdown]
# ### Charts

# %%
permanent.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 8: Modified Permanent Portfolio

# %% [markdown]
# ### Funds

# %% [markdown]
# For portfolio #8, we start with Harry Browne's permanent portfolio from #7 above, and modify it slightly.
#
# * **IWV** — iShares Russell 3000 ETF, for prosperity
# * **EFA** — iShares MSCI EAFE ETF, for international diversification
# * **EEM** — iShares MSCI Emerging Markets ETF, for international diversification beyond developed markets
# * **AGG** — iShares Core U.S. Aggregate Bond ETF, for deflation
# * **GLD** — SPDR Gold Shares, for inflation
#
# This modification adds exposure to emerging markets through EEM, complementing the developed international exposure provided by EFA. It retains the original permanent portfolio's focus on U.S. equities, bonds, and gold, while slightly broadening the international equity allocation, and increasing the overall risk profile. We'll also add 2.0x leverage, to take advantage of the trends when they are in our favor, but understanding that we will likely experience higher drawdows as a result.

# %%
# Modify these
label = "Modified Permanent Portfolio 2x"
leverage = 2.0
fund_list = sorted(["IWV", "EFA", "EEM", "AGG", "GLD"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
mod_permanent = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# ### Results

# %%
mod_permanent.report_stats(table_number)

# %% [markdown]
# ### Discussion

# %% [markdown]
# The high point here is the volatility statistic, which at just under 17% pushes the Sharpe ratio in line with the "all stock" portfolio, but compounds at 11% and nearly matches the returns of the more aggressive 2x levered "all stock" portfolio. The drawdowns remain moderate at 24%, in line with what an investor could handle comfortably, and the overall risk-adjusted performance is quite strong given the leverage employed. And that 24% drawdown? It occured in 2006.
#
# This portfolio largely mitigates the losses during the GFC, COVID, and the 2022 bear market. The combination of diversified asset classes and trend-following signals helps to reduce exposure during market downturns, while still capturing upside during favorable market conditions.

# %% [markdown]
# ### Charts

# %%
mod_permanent.report_plots(figure_number)

# %% [markdown]
# ## Portfolio 9: S&P 500 Sectors

# %% [markdown]
# ### Funds

# %% [markdown]
# The final set of portfolios decompose the S&P 500 into its component sectors as separate funds, using State Street's Select Sector SPDRs. The complication is that the sector structure itself has changed twice, so the fund list has two versions with very different histories.
#
# State Street launched nine Select Sector SPDRs in December 1998, spanning the entire index. Telecommunications, which GICS treated as its own sector, was folded into the technology fund rather than given one of its own. In September 2016 real estate was carved out of financials, and XLRE launched ahead of that change in October 2015. In September 2018 communication services was created out of telecom plus pieces of technology and consumer discretionary, and XLC launched in June 2018.
#
# That gives us the following set of portfolios:
#
# * **The original nine** — XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY. Complete coverage of the index from December 1998 until September 2016, and after the warm-up the backtest runs from December 1999, nearly twenty-seven years. Once real estate left financials in 2016, this portfolio stopped holding it, roughly two to three percent of the index.
# * **All eleven** — the nine plus XLRE and XLC. This is the current sector structure, but XLC's June 2018 inception pushes the backtest start to June 2019, giving barely seven years of usable history.

# %% [markdown]
# ### The Original Nine

# %%
# Modify these
label = "Nine Sectors"
leverage = 1.0
fund_list = sorted(["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"])
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
sectors_9 = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# #### Results

# %%
sectors_9.report_stats(table_number)

# %% [markdown]
# #### Charts

# %%
sectors_9.report_plots(figure_number)

# %% [markdown]
# ### Eleven Sectors

# %%
# Modify these
label = "Eleven Sectors"
leverage = 1.0
fund_list = sorted(
    ["XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY"]
)
fund_weights = [1.0] * len(fund_list)

# Change name of object to match the label
sectors_11 = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
).run()

# %% [markdown]
# #### Results

# %%
sectors_11.report_stats(table_number)

# %% [markdown]
# #### Charts

# %%
sectors_11.report_plots(figure_number)

# %% [markdown]
# ### Combined Sectors

# %% [markdown]
# This run combines the two above. It trades the original nine sectors from the start, and folds in XLRE and XLC as each one's signal has a full 12 months of history, at which point the allocation is split evenly across 10 and then 11 funds. The equal weight buy and hold benchmark does the same, rebalancing once to equal weight on each fold in date and holding in between. This is a slight difference from a pure buy and hold approach - but is the cleanest way to pull in the additional two funds without completelty rewriting the benchmark.

# %%
# Modify these
label = "Combined Sectors"
leverage = 1.0
fund_list = sorted(
    ["XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY"]
)
fund_weights = [1.0] * len(fund_list)
staggered_inception = True

# Change name of object to match the label
sectors_combined = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
    staggered_inception=staggered_inception,
).run()

# %% [markdown]
# #### Results

# %%
sectors_combined.report_stats(table_number)

# %% [markdown]
# #### Discussion

# %% [markdown]
# Over twenty-seven years, the combined sector model compounded at 6.7% against the benchmark's 8.1%, giving up 1.4 points per year, while cutting volatility from 17.9% to 9.6%, lifting Sharpe from 0.525 to 0.723, raising MAR from 0.155 to 0.487, and reducing the max drawdown from 52.2% to 13.8%. Two sectors individually lost more than 80%, XLF at 82.7% and XLK at 82.0% - losses that are completedly mitigated with trend following. In the annual table, the model beat its benchmark in only seven years out of twenty-seven (2001, 2002, 2008, 2009, 2011, 2014, and 2018). Its worst years relative to the benchmark were 2019 (-15.5 points), 2010 (-13.4), and 2023 (-9.9), while in 2020 it trailed by only 3.2 points (7.2% against 10.4%). The eleven sector run, starting in July 2019, compounded at 7.9% against 12.2%, giving up 4.3 points, the largest shortfall among the unlevered portfolios, while still improving Sharpe from 0.719 to 0.848, MAR from 0.343 to 0.627, and the max drawdown from 35.6% to 12.6%.
#
# A model that averages roughly 70% invested cannot keep up with a benchmark that is always fully invested, so it trails in strong up years and recoveries, when it has just de-risked and only re-risks on a monthly schedule. It earns that back in sustained declines like 2002 and 2008, where exposure stays low for a year or more. What it does not do is whipsaw - a signal computed on month end closes did not round-trip through the COVID crash, so a V-shaped decline cost a few points of lag rather than a catastrophe. There is timing luck at play here as well. The eleven sector run has no grinding bear market to recoup anything in, and it contains XLK compounding at 21.7%, so holding cash cost performance without any benefit; even so, it improved every measure but return.

# %% [markdown]
# #### Charts

# %%
sectors_combined.report_plots(figure_number)

# %% [markdown]
# #### Leverage

# %% [markdown]
# Now that we have the combined sector portfolio, let's apply the leverage analysis. We'll use a range of leverage multiples to see how the portfolio performs under different levels of leverage.

# %%
# 1.0 is included as the unlevered baseline every other row is measured against
leverage_list = [1.0, 1.25, 1.5, 1.75, 2.0]

# Columns shown for each leverage sweep
leverage_columns = [
    "Leverage",
    "Mean Gross Exposure",
    "Days Borrowing",
    "CAGR",
    "Volatility",
    "Sharpe",
    "Max Drawdown",
    "MAR Ratio",
    "Interest Earned",
    "Interest Paid",
    "Final Value",
]

# %%
# Re-run the backtest at each leverage factor, reusing the signals already computed
leverage_combined = sectors_combined.sweep({"leverage": leverage_list})[
    leverage_columns
]

display(
    Markdown(
        f"Table {next(table_number)}: Combined Sectors, Portfolio Level Leverage Sweep"
    )
)
display(leverage_combined)

# %% [markdown]
# #### What Leverage Does

# %% [markdown]
# Table 44 illustrates the results of the leverage sweep. CAGR increases with approximately the square root of the leverage, volatility linearly with the leverage multiple, drawdown roughly 1.25x the leverage multiple, and MAR roughly inversely with leverage. Interestingly, Sharpe ratios remain more stable than the other metrics, and that's the result of the increase in mean return vs the increase in volatility. This behavior aligns with theoretical expectations for leveraged portfolios, where returns scale with leverage but risk measures such as volatility and drawdown increase at higher rates.
#
# With the above in mind, let's run one final portfolio - combined sectors 2x, to give us the details on the 2x leveraged sector portfolio.

# %% [markdown]
# ## Portfolio 10: Combined Sectors (2.0x Leverage)

# %% [markdown]
# ### Funds

# %% [markdown]
# Here we have the same 11 funds:
#
# * **XLB** — Materials Select Sector SPDR Fund
# * **XLC** — Communication Services Select Sector SPDR Fund
# * **XLE** — Energy Select Sector SPDR Fund
# * **XLF** — Financial Select Sector SPDR Fund
# * **XLI** — Industrial Select Sector SPDR Fund
# * **XLK** — Technology Select Sector SPDR Fund
# * **XLP** — Consumer Staples Select Sector SPDR Fund
# * **XLRE** — Real Estate Select Sector SPDR Fund
# * **XLU** — Utilities Select Sector SPDR Fund
# * **XLV** — Health Care Select Sector SPDR Fund
# * **XLY** — Consumer Discretionary Select Sector SPDR Fund

# %%
# Modify these
label = "Combined Sectors 2x"
leverage = 2.0
fund_list = sorted(
    ["XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY"]
)
fund_weights = [1.0] * len(fund_list)
staggered_inception = True

# Change name of object to match the label
sectors_combined_2x = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=MA_TYPE,
    ma_list=MA_LIST,
    cash_rate=CASH_RATE,
    starting_cash=STARTING_CASH,
    cash_contrib=CASH_CONTRIB,
    rebal_interval=REBAL_INTERVAL,
    trans_cost_pct=TRANS_COST_PCT,
    leverage=leverage,
    borrow_spread=BORROW_SPREAD,
    label=label,
    data_dir=DATA_DIR,
    staggered_inception=staggered_inception,
).run()

# %% [markdown]
# ### Results

# %%
sectors_combined_2x.report_stats(table_number)

# %% [markdown]
# ### Discussion

# %% [markdown]
# In the previous discussion we saw the change in statistics due to leverage, but this gives us a clearer picture of how the 2x leverage impacts the overall portfolio performance, risk, and drawdowns compared to the unlevered version. CAGR increases from 8.3% to 10%,  

# %% [markdown]
# ### Charts

# %%
sectors_combined_2x.report_plots(figure_number)

# %% [markdown]
# ## Comparison

# %% [markdown]
# ### All Portfolios, Trend Model and Benchmark

# %% [markdown]
# The tables below pull all 10 trend models together alongside the equal weighted buy and hold benchmark each one was measured against. Here we are attempting to measure not which row is largest, but which pairs show the biggest gap between the model and its own benchmark.
#
# The samples are not the same, and the start date column is there to keep that visible. They run from 1994 to 2015, a span of twenty-one years in starting points. Only a few portfolios include the dot-com bubble, more include the GFC, and all include COVID and the 2022 bear market.

# %%
summary_rows = []

for label, result in [
    ("Diversified", diversified),
    ("S&P 500", s_and_p),
    ("All Stock", all_stock),
    ("All Stock 2x", all_stock_2x),
    ("Leveraged Stock 2x", leveraged_2x),
    ("Leveraged Stock 3x", leveraged_3x),
    ("Permanent Portfolio", permanent),
    ("Modified Permanent Portfolio 2x", mod_permanent),
    ("Combined Sectors", sectors_combined),
    ("Combined Sectors 2x", sectors_combined_2x),
]:
    stats = result.sum_stats
    strat = result.strat

    for series in ["Trend Model", "Equal Weight Buy & Hold"]:
        row = stats.loc[series]
        summary_rows.append(
            {
                "Portfolio": label,
                "Series": series,
                "Start": result.start_date,
                "Funds": len(result.fund_list),
                "Mean Return": row["Annual Mean Return (Arithmetic)"],
                "CAGR": row["CAGR (Geometric)"],
                "Volatility": row["Annualized Volatility"],
                "Sharpe": row["Annualized Sharpe Ratio"],
                "Max Drawdown": row["Max Drawdown"],
                "MAR Ratio": row["MAR Ratio"],
            }
        )

portfolio_summary = pd.DataFrame(summary_rows)

display(
    Markdown(
        f"Table {next(table_number)}: All Portfolios Side By Side, Trend Model vs Buy & Hold"
    )
)
display(portfolio_summary.style.hide(axis="index"))

# %%
contribution_rows = []

for label, result in [
    ("Diversified", diversified),
    ("S&P 500", s_and_p),
    ("All Stock", all_stock),
    ("All Stock 2x", all_stock_2x),
    ("Leveraged Stock 2x", leveraged_2x),
    ("Leveraged Stock 3x", leveraged_3x),
    ("Permanent Portfolio", permanent),
    ("Modified Permanent Portfolio 2x", mod_permanent),
    ("Combined Sectors", sectors_combined),
    ("Combined Sectors 2x", sectors_combined_2x),
]:
    stats = result.sum_stats
    model = stats.loc["Trend Model"]
    bench = stats.loc["Equal Weight Buy & Hold"]
    strat = result.strat

    contribution_rows.append(
        {
            "Portfolio": label,
            "Mean Invested": strat["Total_AA_%_Invested"].mean(),
            "CAGR Change": model["CAGR (Geometric)"] - bench["CAGR (Geometric)"],
            "Volatility Change": model["Annualized Volatility"]
            - bench["Annualized Volatility"],
            "Sharpe Change": model["Annualized Sharpe Ratio"]
            - bench["Annualized Sharpe Ratio"],
            "Drawdown Change": model["Max Drawdown"] - bench["Max Drawdown"],
            "MAR Change": model["MAR Ratio"] - bench["MAR Ratio"],
        }
    )

contribution = pd.DataFrame(contribution_rows)

display(
    Markdown(f"Table {next(table_number)}: The Trend Model's Contribution By Portfolio")
)
display(contribution.style.hide(axis="index"))

# %% [markdown]
# There are only a few cases where the trend model outperforms its benchmark on a total return basis - the combined sectors 2x portfolio, the modified permanent 2x portfolio, and the all stock 2x portfolio. Note specifically that in every case, the volatility is slightly higher, but the Sharpe ratio is higher, the drawdown is lower, and the MAR ratio is higher as well.

# %% [markdown]
# ### Narrowing The Field

# %% [markdown]
# With the above comparison, we'll now narrow the field down to the following:
#
# * S&P 500
# * All Stock 2x
# * Modified Permanent Portfolio 2x
# * Combined Sectors 2x
#
# For this final comparison, we'll use the buy and hold S&P 500 as the benchmark.

# %%
summary_rows = []

for label, result in [
    ("S&P 500", s_and_p),
]:
    stats = result.sum_stats
    strat = result.strat

    for series in ["Trend Model", "Equal Weight Buy & Hold"]:
        row = stats.loc[series]
        summary_rows.append(
            {
                "Portfolio": label,
                "Series": series,
                "Start": result.start_date,
                "Funds": len(result.fund_list),
                "Mean Return": row["Annual Mean Return (Arithmetic)"],
                "CAGR": row["CAGR (Geometric)"],
                "Volatility": row["Annualized Volatility"],
                "Sharpe": row["Annualized Sharpe Ratio"],
                "Max Drawdown": row["Max Drawdown"],
                "MAR Ratio": row["MAR Ratio"],
            }
        )

for label, result in [
    ("All Stock 2x", all_stock_2x),
    ("Modified Permanent Portfolio 2x", mod_permanent),
    ("Combined Sectors 2x", sectors_combined_2x),
]:
    stats = result.sum_stats
    strat = result.strat

    for series in ["Trend Model"]:
        row = stats.loc[series]
        summary_rows.append(
            {
                "Portfolio": label,
                "Series": series,
                "Start": result.start_date,
                "Funds": len(result.fund_list),
                "Mean Return": row["Annual Mean Return (Arithmetic)"],
                "CAGR": row["CAGR (Geometric)"],
                "Volatility": row["Annualized Volatility"],
                "Sharpe": row["Annualized Sharpe Ratio"],
                "Max Drawdown": row["Max Drawdown"],
                "MAR Ratio": row["MAR Ratio"],
            }
        )

portfolio_summary = pd.DataFrame(summary_rows)

display(
    Markdown(
        f"Table {next(table_number)}: All Portfolios Side By Side, Trend Model vs Buy & Hold"
    )
)
display(portfolio_summary.style.hide(axis="index"))

# %%
growth = pd.concat(
    [
        s_and_p.comparison["SPY Buy & Hold"].rename("S&P 500 Buy & Hold"),
        s_and_p.strat["Total_Value"].rename("S&P 500 - Trend"),
        all_stock_2x.strat["Total_Value"].rename("All Stock 2x - Trend"),
        mod_permanent.strat["Total_Value"].rename(
            "Modified Permanent Portfolio 2x - Trend"
        ),
        sectors_combined_2x.strat["Total_Value"].rename("Combined Sectors 2x - Trend"),
    ],
    axis=1,
)

plot_time_series(
    df=growth,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Trend Model Portfolio Value, $10,000 Initial Allocation",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Portfolio Value ($)",
    y_format="Decimal",
    y_format_decimal_places=0,
    y_tick_spacing="Auto",
    y_tick_rotation=0,
    y_min=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

# %%
growth_drawdown = growth / growth.cummax() - 1

plot_time_series(
    df=growth_drawdown,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Trend Model Drawdown",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Drawdown",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing="Auto",
    y_tick_rotation=0,
    y_max=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

# %% [markdown]
# But this isn't a true comparison given the date ranges. So let's normalize the portfolio values to start at the same point.

# %%
growth = pd.concat(
    [
        s_and_p.comparison["SPY Buy & Hold"].rename("S&P 500 Buy & Hold"),
        s_and_p.strat["Total_Value"].rename("S&P 500 - Trend"),
        all_stock_2x.strat["Total_Value"].rename("All Stock 2x - Trend"),
        mod_permanent.strat["Total_Value"].rename(
            "Modified Permanent Portfolio 2x - Trend"
        ),
        sectors_combined_2x.strat["Total_Value"].rename("Combined Sectors 2x - Trend"),
    ],
    axis=1,
)

# Portfolio whose start date every series is normalized to; any column of growth:
# "S&P 500 Buy & Hold", "S&P 500 - Trend", "All Stock 2x - Trend",
# "Modified Permanent Portfolio 2x - Trend", "Combined Sectors 2x - Trend"
normalize_to = "Combined Sectors 2x - Trend"

# Start every series on the chosen portfolio's first date, rebased to $10,000.
# A series that starts later than that is rebased on its own first date.
normalize_start = growth[normalize_to].first_valid_index()
growth_normalized = growth.loc[normalize_start:]
growth_normalized = (
    growth_normalized / growth_normalized.bfill().iloc[0] * s_and_p.starting_cash
)

plot_time_series(
    df=growth_normalized,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Trend Model Portfolio Value, $10,000 Initial Allocation, Normalized to {normalize_to} Start ({normalize_start:%Y-%m-%d})",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Portfolio Value ($)",
    y_format="Decimal",
    y_format_decimal_places=0,
    y_tick_spacing="Auto",
    y_tick_rotation=0,
    y_min=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

# %%
growth_drawdown = growth / growth.cummax() - 1

plot_time_series(
    df=growth_drawdown,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Trend Model Drawdown",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Drawdown",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing="Auto",
    y_tick_rotation=0,
    y_max=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

# %% [markdown]
# These plots tell a completely different story. Granted, we have a date range limited to beginning in 2000/2004/2005 (depending on portfolio), but over the past 26 years, one would have been better off with 3 out of the 4 trend portfolio options. And an argument could be made that holding the S&P 500 trend portfolio would have been a better overall experience for an investor.

# %% [markdown]
# ## Conclusion

# %% [markdown]
# Using our model from part 1 and increasing the number of portfolio combinations produced a very interesting set of results.
#
# 1. **The trend overlay nearly always costs return for unlevered portfolios and that sacrific is not worth it.**
#
# We see this illustrated in the isolated comparison of what the trend overlay does to each portfolio's summary statistics.
#
# 2. **The trend overlay significantly reduces volatility and increases Sharpe ratios.**
#
# We also see this illustrated in the comparion. The old exceptions to this pattern are the leveraged 2x and 3x ETF portfolios. Those lose return, and reduce volatility, but not enough to actually increase the Sharpe ratio. This is a result of the variance drag that we saw and discussed in those sections.
#
# 3. **The trend overlay dramatically reduces drawdowns.**
#
# It is categorically true that the trend overlay dramatically reduces drawdowns across all portfolios it is applied to. This is not a surprise, but is the expected behavior given the design of the model.
#
# 4. **MAR ratios improve across all portfolios with the trend overlay applied.**
#
# The MAR ratio, which measures compound return to maximum drawdown, increase across all trend portfolios. The increases are minimal for the leveraged 2x and 3x ETF portfolios, but for the remainder this increase is significant.
#
# 5. **Diversification helps, but is not the primary driver.**
#
# We can see that diversification across asset classes and geography provides benefits. The global all stock 2x portfolio sees a benefit in 2012-2013 when emerging markets performed well and the S&P was flat. The modified permanent portfolio 2x see this a benefit in 2024 and 2025 from holding gold.
#
# 6. **The model responds slower to rallies and declines.**
#
# When the market rallies or declines, the model does not immediately adjust to the new trend. It takes time for the moving averages to reflect the change in market direction, causing a lag in the model's response. This can help during whipsaw periods by avoiding premature trades that would otherwise occur if the model reacted instantly to short-term fluctuations, but it also means the model may miss out on the initial part of sustained trends.
#
# 7. **The financing costs are real, but are worth it.**
#
# The leveraged portfolios do pay substantial financing costs, but these costs are more than offset by the additional returns generated through leverage, making the overall strategy worthwhile for investors who can manage the associated risks.
#
# 8. **Investors have a choice.**
#
# At the end of the day, we produce truly three viable portfolios, which investors can choose from based on their preferences.
#
# - For a global stock portfolio, choose the "all stock 2x" portfolio.
# - For a globally diversified, all-weather, risk-managed approach, choose the "modified permanent portfolio 2x" portfolio.
# - For a concentrated U.S. equity portfolio, choose the "combined sectors 2x" portfolio.

# %% [markdown]
# ## Future Investigation
#
# Some areas for future investigation include:
#
# - Adding a monthly contribution to the portfolios and analyzing its impact on long-term performance.
# - Modifying the benchmarks to include monthly or annual rebalancing.
# - Extending the datasets to include more historical data for a longer-term analysis.

# %% [markdown]
# ## References
#
# None

# %% [markdown]
#
