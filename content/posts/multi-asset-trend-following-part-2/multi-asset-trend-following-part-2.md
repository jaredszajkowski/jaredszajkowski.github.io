## Introduction

In [part 1](/posts/multi-asset-trend-following-part-1/) we built a multi-asset trend following model and ran it across ten ETFs. We found that - at a high level - the model was able to reduce volatility and drawdowns significantly, but that came at the expense of returns.

In this post, we will look to vary the combinations of asset classes, lookback periods, weighting schemes, and leverage to vary the portfolio and analyze the return statistics.

## Python Imports


```python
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
```

## Python Functions

Here are the functions needed for this project:

* [backtest_target_weight_portfolio](/posts/reusable-extensible-python-functions-financial-data-analysis/#backtest_target_weight_portfolio): Backtest a portfolio that periodically rebalances toward a set of target weights.
* [create_ma_trend_signals](/posts/reusable-extensible-python-functions-financial-data-analysis/#create_ma_trend_signals): Generate multi-asset trend following target weights from a grid of moving averages.
* [df_info](/posts/reusable-extensible-python-functions-financial-data-analysis/#df_info): Display summary information about a pandas DataFrame.
* [fred_pull_treasuries](/posts/reusable-extensible-python-functions-financial-data-analysis/#fred_pull_treasuries): Download daily Treasury constant maturity yields from FRED, combine them into a single DataFrame, and export it.
* [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
* [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
* [plot_time_series](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_time_series): Plot the time series data from a DataFrame for a specified date range and columns.
* [summary_stats](/posts/reusable-extensible-python-functions-financial-data-analysis/#summary_stats): Generate summary statistics for a series of returns.
* [trend_following_strategy](/posts/reusable-extensible-python-functions-financial-data-analysis/#trend_following_strategy): A class that runs the full multi-asset trend following pipeline, from data to charts, using the functions above.
* [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.


```python
from fred_pull_treasuries import fred_pull_treasuries
from pandas_set_decimal_places import pandas_set_decimal_places
from plot_time_series import plot_time_series
from trend_following_strategy import TrendFollowingStrategy
```


```python
pandas_set_decimal_places(3)
figure_number = count(1)
table_number = count(1)
```

## Strategy Class

Every portfolio in this post is built with the `TrendFollowingStrategy` class from part 1, which takes every model parameter in its constructor and runs the full pipeline: pull and combine the data, build the month end frame, find the warm-up start date, generate signals, backtest, and build the buy and hold benchmarks and summary statistics. Writing out each parameter for each portfolio keeps every portfolio fully described by the code that created it.

Two methods handle the parts that are identical for every portfolio: `report_stats()` displays the inception dates, the traded date range, and the summary statistics we care about, and `report_plots()` draws the four charts each section shows.

## Data

### Cash Rate

As with part 1, the cash rate is a shared setup rather than a per-portfolio detail. We use the 3 month Treasury constant maturity yield from FRED.


```python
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
```

    Cash rate range: 1981-09-01 to 2026-12-08


### Portfolios

We'll start by defining the different portfolios we will analyze.

1. **Diversified (From Part 1)** — IWV, EFA, EEM, IEF, TLT, LQD, HYG, IAU, IYR, GSG. The original diversified portfolio from part 1 with IWV (Russell 3000) in place of IVV, including equities, government bonds, corporate bonds, gold, real estate, and commodities, providing broad exposure across multiple asset classes. This serves as the baseline for comparison with the other portfolios.
2. **S&P 500** — SPY. The S&P 500 index ETF, representing a broad exposure to large-cap U.S. equities. Longest available history among the portfolios considered.
3. **All Stock** — IWV, EFA, EEM. The three equity index ETFs from part 1, with the Russell 3000 in place of the S&P 500 and without the bonds, gold, and real estate that were doing the diversification.
4. **All Stock 2x** — IWV, EFA, EEM. The all stock portfolio run at 2x leverage, borrowing against the portfolio to increase exposure and potential returns.
5. **Leveraged Stock 2x** — SSO, EFO, EET. The same three exposures, with the leverage coming from 2x daily leveraged ETFs instead of borrowing.
6. **Leveraged Stock 3x** — UPRO, EURL, EDC. The same idea again with 3x daily leveraged ETFs.
7. **Permanent Portfolio** — IWV, AGG, IAU, BIL. Harry Browne's four assets in ETF form, following the [permanent portfolio post](/posts/harry-browne-permanent-portfolio/) with two substitutions. A portfolio explicitly designed to hold up in any environment, with a trend-following overlay.
8. **Modified Permanent Portfolio 2x** — IWV, EFA, EEM, AGG, GLD. The permanent portfolio with developed and emerging international equities added and the T-bill sleeve dropped, run at 2x leverage.
9. **S&P 500 Sectors** — the Select Sector SPDRs, in three versions: the original nine from 1999, all eleven from 2019, and a combined run that trades the nine from the start and folds in XLRE and XLC as each becomes available. Still an all equity allocation, but diversified by sector.
10. **Combined Sectors 2x** — the combined sector run at 2x leverage.

The trend model itself is the same for every portfolio, and only the fund list, the leverage, and (for the combined sectors) the staggered inception change. As in part 1, the moving averages are simple averages of month end closes over 3 to 12 months, the resulting target weights are carried forward onto the daily calendar, and the portfolio is marked daily while rebalancing at each month end.

One other note - each portfolio runs over its own maximum available history rather than over a shared sample. EET and EFO did not exist until mid 2009, EURL not until 2014, and shortening the histories would throw away a significant amount of historical data that can add context to performance.


```python
# Set global variables
MA_TYPE = "SMA"
MA_LIST = list(range(3, 13))
STARTING_CASH = 10000
CASH_CONTRIB = 0
REBAL_INTERVAL = "ME"
TRANS_COST_PCT = 0.001
BORROW_SPREAD = 0.015
```

## Portfolio 1: Diversified

### Funds

The first portfolio is the portfolio from part 1, with IWV (Russell 3000) in place of IVV (S&P 500):

* **IWV** - iShares Russell 3000 ETF
* **EFA** - iShares MSCI EAFE ETF
* **EEM** - iShares MSCI Emerging Markets ETF
* **IEF** - iShares 7-10 Year Treasury Bond ETF
* **TLT** - iShares 20+ Year Treasury Bond ETF
* **LQD** - iShares iBoxx $ Investment Grade Corporate Bond ETF
* **HYG** - iShares iBoxx $ High Yield Corporate Bond ETF
* **IAU** - iShares Gold Trust
* **IYR** - iShares U.S. Real Estate ETF
* **GSG** - iShares S&P GSCI Commodity-Indexed Trust



```python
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
```

### Results


```python
diversified.report_stats(table_number)
```


Table 1: Diversified, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>EEM</th>
      <td>2003-04-14</td>
      <td>5953</td>
    </tr>
    <tr>
      <th>EFA</th>
      <td>2001-08-27</td>
      <td>6359</td>
    </tr>
    <tr>
      <th>GSG</th>
      <td>2006-07-21</td>
      <td>5129</td>
    </tr>
    <tr>
      <th>HYG</th>
      <td>2007-04-11</td>
      <td>4949</td>
    </tr>
    <tr>
      <th>IAU</th>
      <td>2005-01-28</td>
      <td>5501</td>
    </tr>
    <tr>
      <th>IEF</th>
      <td>2002-07-30</td>
      <td>6131</td>
    </tr>
    <tr>
      <th>IWV</th>
      <td>2000-05-26</td>
      <td>6674</td>
    </tr>
    <tr>
      <th>IYR</th>
      <td>2000-06-19</td>
      <td>6659</td>
    </tr>
    <tr>
      <th>LQD</th>
      <td>2002-07-30</td>
      <td>6131</td>
    </tr>
    <tr>
      <th>TLT</th>
      <td>2002-07-30</td>
      <td>6131</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2008-04-30
    Backtest end date:   2026-12-09
    Trading days: 4683, rebalances: 224
    Total transaction costs: $706.87
    Average percentage invested: 64.1%
    Total interest earned on cash balance: $1,758.32
    Total interest paid on borrowing: $-0.00
    Net interest: $1,758.32
    Days spent borrowing: 0 of 4,683 trading days (0.0%)
    Final portfolio value: $24,051.43



Table 2: Diversified, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.049</td>
      <td>0.059</td>
      <td>0.825</td>
      <td>0.048</td>
      <td>-0.076</td>
      <td>0.640</td>
    </tr>
    <tr>
      <th>EEM Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.069</td>
      <td>0.276</td>
      <td>0.250</td>
      <td>0.032</td>
      <td>-0.643</td>
      <td>0.049</td>
    </tr>
    <tr>
      <th>EFA Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.069</td>
      <td>0.217</td>
      <td>0.320</td>
      <td>0.047</td>
      <td>-0.583</td>
      <td>0.080</td>
    </tr>
    <tr>
      <th>GSG Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>-0.008</td>
      <td>0.236</td>
      <td>-0.032</td>
      <td>-0.035</td>
      <td>-0.896</td>
      <td>-0.039</td>
    </tr>
    <tr>
      <th>HYG Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.054</td>
      <td>0.109</td>
      <td>0.493</td>
      <td>0.049</td>
      <td>-0.342</td>
      <td>0.143</td>
    </tr>
    <tr>
      <th>IAU Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.094</td>
      <td>0.182</td>
      <td>0.514</td>
      <td>0.080</td>
      <td>-0.451</td>
      <td>0.177</td>
    </tr>
    <tr>
      <th>IEF Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.028</td>
      <td>0.069</td>
      <td>0.411</td>
      <td>0.026</td>
      <td>-0.239</td>
      <td>0.110</td>
    </tr>
    <tr>
      <th>IWV Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.125</td>
      <td>0.199</td>
      <td>0.625</td>
      <td>0.110</td>
      <td>-0.519</td>
      <td>0.213</td>
    </tr>
    <tr>
      <th>IYR Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.097</td>
      <td>0.283</td>
      <td>0.341</td>
      <td>0.058</td>
      <td>-0.675</td>
      <td>0.086</td>
    </tr>
    <tr>
      <th>LQD Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.042</td>
      <td>0.089</td>
      <td>0.469</td>
      <td>0.038</td>
      <td>-0.250</td>
      <td>0.154</td>
    </tr>
    <tr>
      <th>TLT Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.035</td>
      <td>0.152</td>
      <td>0.229</td>
      <td>0.024</td>
      <td>-0.484</td>
      <td>0.049</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2008-05-01</td>
      <td>2026-12-09</td>
      <td>0.057</td>
      <td>0.103</td>
      <td>0.558</td>
      <td>0.053</td>
      <td>-0.330</td>
      <td>0.162</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

The trend model compounded at 4.8% against the equal weight portfolio's 5.3%, giving up 0.6 points per year, while cutting volatility from 10.3% to 5.9% and the max drawdown from 32.9% to 7.6%. Sharpe improved from 0.55 to 0.82 and MAR from 0.16 to 0.64.

Apart from IWV replacing IVV, this is the same portfolio covered in part 1, so refer to part 1 for the full discussion. It is generally the baseline that the other portfolios are compared against.

### Charts


```python
diversified.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_26_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_26_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_26_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_26_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_26_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_26_5.png)
    


## Portfolio 2: S&P 500

### Funds

* **SPY** - State Street SPDR S&P 500 ETF Trust


```python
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
```

### Results


```python
s_and_p.report_stats(table_number)
```


Table 3: S&P 500, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>SPY</th>
      <td>1993-01-29</td>
      <td>8524</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 1994-01-31
    Backtest end date:   2026-12-09
    Trading days: 8270, rebalances: 395
    Total transaction costs: $4,033.49
    Average percentage invested: 74.4%
    Total interest earned on cash balance: $9,562.94
    Total interest paid on borrowing: $0.00
    Net interest: $9,562.94
    Days spent borrowing: 0 of 8,270 trading days (0.0%)
    Final portfolio value: $179,425.75



Table 4: S&P 500, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>1994-02-01</td>
      <td>2026-12-09</td>
      <td>0.095</td>
      <td>0.119</td>
      <td>0.801</td>
      <td>0.092</td>
      <td>-0.201</td>
      <td>0.458</td>
    </tr>
    <tr>
      <th>SPY Buy &amp; Hold</th>
      <td>1994-02-01</td>
      <td>2026-12-09</td>
      <td>0.118</td>
      <td>0.188</td>
      <td>0.628</td>
      <td>0.105</td>
      <td>-0.552</td>
      <td>0.191</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>1994-02-01</td>
      <td>2026-12-09</td>
      <td>0.118</td>
      <td>0.188</td>
      <td>0.628</td>
      <td>0.105</td>
      <td>-0.552</td>
      <td>0.191</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

Over nearly 33 years, the model compounded at 9.2% against the index's 10.5%, giving up 1.3 points per year, while reducing volatility from 19% to 12% and the max drawdown from 55% to 20%. Sharpe improved from 0.63 to 0.80 and MAR from 0.19 to 0.46.

This is the most important benchmark in the post, because it has no diversification to hide behind. One fund means $N_t = 1$, so the cap on a single holding is the entire portfolio and the model's only decision is how much of the S&P 500 to own at any moment. Whatever happens here comes down to timing alone, and overall the model works - substantial improvements in risk with a modest sacrifice of return. It is also the longest sample here, starting in January 1994, and as such contains the dot-com bubble, the GFC, and the COVID bear markets. This is useful to remember for context going forward, as we compare to other fund combinations with shorter histories.

### Charts


```python
s_and_p.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_36_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_36_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_36_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_36_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_36_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_36_5.png)
    


## Portfolio 3: All Stock

### Funds

* **IWV** - iShares Russell 3000 ETF
* **EFA** - iShares MSCI EAFE ETF
* **EEM** - iShares MSCI Emerging Markets ETF


```python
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
```

### Results


```python
all_stock.report_stats(table_number)
```


Table 5: All Stock, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>EEM</th>
      <td>2003-04-14</td>
      <td>5953</td>
    </tr>
    <tr>
      <th>EFA</th>
      <td>2001-08-27</td>
      <td>6359</td>
    </tr>
    <tr>
      <th>IWV</th>
      <td>2000-05-26</td>
      <td>6674</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2004-04-30
    Backtest end date:   2026-12-09
    Trading days: 5689, rebalances: 272
    Total transaction costs: $1,400.19
    Average percentage invested: 69.5%
    Total interest earned on cash balance: $3,060.95
    Total interest paid on borrowing: $0.00
    Net interest: $3,060.95
    Days spent borrowing: 0 of 5,689 trading days (0.0%)
    Final portfolio value: $57,826.65



Table 6: All Stock, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.085</td>
      <td>0.120</td>
      <td>0.707</td>
      <td>0.081</td>
      <td>-0.171</td>
      <td>0.473</td>
    </tr>
    <tr>
      <th>EEM Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.111</td>
      <td>0.275</td>
      <td>0.403</td>
      <td>0.076</td>
      <td>-0.664</td>
      <td>0.114</td>
    </tr>
    <tr>
      <th>EFA Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.085</td>
      <td>0.208</td>
      <td>0.411</td>
      <td>0.066</td>
      <td>-0.610</td>
      <td>0.108</td>
    </tr>
    <tr>
      <th>IWV Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.118</td>
      <td>0.189</td>
      <td>0.622</td>
      <td>0.105</td>
      <td>-0.556</td>
      <td>0.189</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.106</td>
      <td>0.220</td>
      <td>0.481</td>
      <td>0.085</td>
      <td>-0.601</td>
      <td>0.142</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

Here we introduce geographic diversification, adding developed and emerging markets to the U.S. total market (Russell 3000). The model compounded at 8.1% against the equal weighted basket's 8.5%, a concession of just 0.4 points per year, while reducing volatility from 22% to 12%. Sharpe improved from 0.48 to 0.71, MAR from 0.14 to 0.47, and the max drawdown fell from 60% to 17%.

Despite using a single asset class (equities), we still see meaningful diversification benefits. The three funds don't always trend together, so the model can transition out of one, while holding another, which lets it reduce volatility and drawdowns while maintaining a competitive return. The sample starts in May 2004, so it contains the GFC, COVID, and 2022.

One other point - the US has dominated markets since the Japanese bubble popped in the 1990s. As hard as it is for investors to stomach, it is a prudent decision to diversify geographically, as the dominant market has shifted over time, and the US will likely eventually lose the lead.

### Charts


```python
all_stock.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_46_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_46_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_46_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_46_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_46_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_46_5.png)
    


## Portfolio 4: All Stock (2.0x Leverage)

### Funds

* **IWV** - iShares Russell 3000 ETF
* **EFA** - iShares MSCI EAFE ETF
* **EEM** - iShares MSCI Emerging Markets ETF


```python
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
```

### Results


```python
all_stock_2x.report_stats(table_number)
```


Table 7: All Stock 2x, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>EEM</th>
      <td>2003-04-14</td>
      <td>5953</td>
    </tr>
    <tr>
      <th>EFA</th>
      <td>2001-08-27</td>
      <td>6359</td>
    </tr>
    <tr>
      <th>IWV</th>
      <td>2000-05-26</td>
      <td>6674</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2004-04-30
    Backtest end date:   2026-12-09
    Trading days: 5689, rebalances: 272
    Total transaction costs: $5,776.01
    Average percentage invested: 138.7%
    Total interest earned on cash balance: $3,145.23
    Total interest paid on borrowing: $29,995.43
    Net interest: $-26,850.20
    Days spent borrowing: 4,111 of 5,689 trading days (72.3%)
    Final portfolio value: $145,844.64



Table 8: All Stock 2x, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.148</td>
      <td>0.243</td>
      <td>0.611</td>
      <td>0.126</td>
      <td>-0.324</td>
      <td>0.389</td>
    </tr>
    <tr>
      <th>EEM Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.111</td>
      <td>0.275</td>
      <td>0.403</td>
      <td>0.076</td>
      <td>-0.664</td>
      <td>0.114</td>
    </tr>
    <tr>
      <th>EFA Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.085</td>
      <td>0.208</td>
      <td>0.411</td>
      <td>0.066</td>
      <td>-0.610</td>
      <td>0.108</td>
    </tr>
    <tr>
      <th>IWV Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.118</td>
      <td>0.189</td>
      <td>0.622</td>
      <td>0.105</td>
      <td>-0.556</td>
      <td>0.189</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2004-05-03</td>
      <td>2026-12-09</td>
      <td>0.106</td>
      <td>0.220</td>
      <td>0.481</td>
      <td>0.085</td>
      <td>-0.601</td>
      <td>0.142</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

For this example, we take the all stock fund set from portfolio #3 and introduce 2x leverage. This improves the compounded return from 8% to nearly 13% per year, a meaningful increase in performance, but it comes at the expense of doubling the volatility from 12.0% to 24%. The max drawdown rises from 17% to 33%, still manageable but certainly worth considering, and Sharpe falls from 0.70 to 0.61. Against unlevered equal weight buy and hold, the leveraged model earns 4 points more per year (12.5% against 8.5%) with slightly higher volatility (24.3% against 22%) and roughly half the drawdown (32.8% against 60%). The ending value is $145,800 against $57,072 for the unlevered model, but the portfolio paid $26,864 in net interest and its transaction costs rose from $1,400 to $5,776, highlighting the additional costs associated with leverage.

The leverage here is applied at the portfolio level. The model only borrows when the signals push the target weights above 100%, so the borrowing happens during strong trends, and on average it was nearly 139% invested. Since the funds themselves are unlevered, there is no daily reset and none of the variance drag that we'll see in the leveraged ETF portfolios next. The cost shows up instead as interest at the 3 month bill rate plus 1.5%, which is why the risk-adjusted numbers slip even as the return rises. The result is a trend model with roughly the volatility of buy and hold, a higher return, and a far smaller drawdown.

### Charts


```python
all_stock_2x.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_56_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_56_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_56_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_56_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_56_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_56_5.png)
    


## Portfolio 5: Leveraged Stock (2x)

### Funds

* **SSO** - ProShares Ultra S&P500
* **EFO** - ProShares Ultra MSCI EAFE
* **EET** - ProShares Ultra MSCI Emerging Markets


```python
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
```

### Results


```python
leveraged_2x.report_stats(table_number)
```


Table 9: Leveraged Stock 2x, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>EET</th>
      <td>2009-06-04</td>
      <td>4407</td>
    </tr>
    <tr>
      <th>EFO</th>
      <td>2009-06-04</td>
      <td>4407</td>
    </tr>
    <tr>
      <th>SSO</th>
      <td>2006-06-21</td>
      <td>5150</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2010-06-30
    Backtest end date:   2026-12-09
    Trading days: 4137, rebalances: 198
    Total transaction costs: $786.20
    Average percentage invested: 64.7%
    Total interest earned on cash balance: $2,094.07
    Total interest paid on borrowing: $0.00
    Net interest: $2,094.07
    Days spent borrowing: 0 of 4,137 trading days (0.0%)
    Final portfolio value: $37,727.47



Table 10: Leveraged Stock 2x, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2010-07-01</td>
      <td>2026-12-09</td>
      <td>0.100</td>
      <td>0.195</td>
      <td>0.514</td>
      <td>0.084</td>
      <td>-0.281</td>
      <td>0.300</td>
    </tr>
    <tr>
      <th>EET Buy &amp; Hold</th>
      <td>2010-07-01</td>
      <td>2026-12-09</td>
      <td>0.109</td>
      <td>0.428</td>
      <td>0.255</td>
      <td>0.017</td>
      <td>-0.717</td>
      <td>0.024</td>
    </tr>
    <tr>
      <th>EFO Buy &amp; Hold</th>
      <td>2010-07-01</td>
      <td>2026-12-09</td>
      <td>0.159</td>
      <td>0.387</td>
      <td>0.411</td>
      <td>0.087</td>
      <td>-0.635</td>
      <td>0.137</td>
    </tr>
    <tr>
      <th>SSO Buy &amp; Hold</th>
      <td>2010-07-01</td>
      <td>2026-12-09</td>
      <td>0.272</td>
      <td>0.340</td>
      <td>0.799</td>
      <td>0.238</td>
      <td>-0.593</td>
      <td>0.401</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2010-07-01</td>
      <td>2026-12-09</td>
      <td>0.214</td>
      <td>0.342</td>
      <td>0.627</td>
      <td>0.168</td>
      <td>-0.587</td>
      <td>0.286</td>
    </tr>
  </tbody>
</table>
</div>


### Variance Drag

The idea with using the 2x levered funds (inside of actual leverage in the portfolio) is that trend following *should* reduce the volatility decay that can consume leveraged ETFs. Here we test that idea using the difference between a fund's arithmetic mean return and its geometric return, which is the drag imposed by its own volatility. Here we list both for every series, which shows how much of each one's return was consumed by the path it took to get there.


```python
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
```


Table 11: Leveraged Stock 2x, Variance Drag



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Arithmetic Mean</th>
      <th>CAGR (Geometric)</th>
      <th>Volatility</th>
      <th>Variance Drag</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>0.100</td>
      <td>0.084</td>
      <td>0.195</td>
      <td>0.016</td>
    </tr>
    <tr>
      <th>EET Buy &amp; Hold</th>
      <td>0.109</td>
      <td>0.017</td>
      <td>0.428</td>
      <td>0.092</td>
    </tr>
    <tr>
      <th>EFO Buy &amp; Hold</th>
      <td>0.159</td>
      <td>0.087</td>
      <td>0.387</td>
      <td>0.072</td>
    </tr>
    <tr>
      <th>SSO Buy &amp; Hold</th>
      <td>0.272</td>
      <td>0.238</td>
      <td>0.340</td>
      <td>0.034</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>0.214</td>
      <td>0.168</td>
      <td>0.342</td>
      <td>0.046</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

The variance drag on EET is enormous at 9.2%. It's mean return is 10.8% a year but compounded at only 1.5%, which tells us that its path was highly volatile, with large swings that significantly eroded the final compounded result. EFO lost 7.2% to drag and SSO 3.4%. The trend model is still making an impact, though, by reducing the variance drag from 4.6% for equal weight to 1.6%, a savings of 3.0% per year. The cost is that it gave up 11.4% of arithmetic return to get there (10.0% against 21.4%), so it compounded at 8.4% against equal weight's 16.7% and its Sharpe ratio fell from 0.625 to 0.514. In exchange, the max drawdown was cut roughly in half, from 58.7% to 28.1%, and the MAR ratio edged up from 0.285 to 0.300.

Trend following does what we hoped against variance drag, but the savings is small compared to the return it gives up. Whether that trade is worth it depends on the sample. This portfolio starts in mid 2010 and never sees a long, grinding decline like 2002 or 2008, which is exactly where the model should earn what it gives up the rest of the time. Over a sample that is mostly one long uptrend, standing aside is expensive, as SSO compounding at 23.7% shows. For an investor who cares more about worst-case loss than volatility, the trend version is still the better ride.

One final point here, with regard to black swan events or other market dislocations. During a market sell-off spurred by news or other unexpected event, the levered funds will feel that in a way that none of the other funds do. Rebalancing the portfolio on a monthly basis doesn't help mitigate those situations at all, and the leverage at the fund level only amplifies the volatility experienced by the portfolio.

### Charts


```python
leveraged_2x.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_69_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_69_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_69_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_69_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_69_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_69_5.png)
    


## Portfolio 6: Leveraged Stock (3x)

### Funds

The next portfolio pushes the same idea to 3x daily leverage:

* **UPRO** - ProShares UltraPro S&P500
* **EURL** - Direxion Daily FTSE Europe Bull 3X Shares
* **EDC** - Direxion Daily MSCI Emerging Markets Bull 3X Shares

Two compromises are used with list of funds. The first is that there is no 3x EAFE fund. Direxion ran one, DZK, from 2009 until it was delisted in October 2020, which makes it useless for a backtest ending today. EURL is the closest available substitute, but it still differs quite a bit. FTSE Europe excludes Japan and Australia, which are roughly a quarter of EAFE by weight. The developed international sleeve here is therefore a narrower and more concentrated exposure than the EFO sleeve it is meant to parallel.

The second compromise is the sample. EURL launched in January 2014, so after the warm-up this portfolio cannot start until 2015. That is five years later than the 2x portfolio and eleven years later than the all stock portfolio. It does contain two true equity bear markets, COVID in 2020 and the 2022 decline, so it does include market volatility. What it lacks is a *slow* decline, such as the dot-com bubble or GFC, which (as we mentioned in the portfolio #5 discussion) are the episodes where this model attempts to recoup the returns that it gives up the rest of the time.


```python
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
```

### Results


```python
leveraged_3x.report_stats(table_number)
```


Table 12: Leveraged Stock 3x, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>EDC</th>
      <td>2008-12-30</td>
      <td>4514</td>
    </tr>
    <tr>
      <th>EURL</th>
      <td>2014-01-22</td>
      <td>3241</td>
    </tr>
    <tr>
      <th>UPRO</th>
      <td>2009-06-25</td>
      <td>4392</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2015-01-30
    Backtest end date:   2026-12-09
    Trading days: 2983, rebalances: 143
    Total transaction costs: $486.81
    Average percentage invested: 59.9%
    Total interest earned on cash balance: $1,637.26
    Total interest paid on borrowing: $0.00
    Net interest: $1,637.26
    Days spent borrowing: 0 of 2,983 trading days (0.0%)
    Final portfolio value: $27,800.92



Table 13: Leveraged Stock 3x, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2015-02-02</td>
      <td>2026-12-09</td>
      <td>0.126</td>
      <td>0.281</td>
      <td>0.449</td>
      <td>0.090</td>
      <td>-0.427</td>
      <td>0.212</td>
    </tr>
    <tr>
      <th>EDC Buy &amp; Hold</th>
      <td>2015-02-02</td>
      <td>2026-12-09</td>
      <td>0.163</td>
      <td>0.631</td>
      <td>0.259</td>
      <td>-0.039</td>
      <td>-0.870</td>
      <td>-0.044</td>
    </tr>
    <tr>
      <th>EURL Buy &amp; Hold</th>
      <td>2015-02-02</td>
      <td>2026-12-09</td>
      <td>0.198</td>
      <td>0.552</td>
      <td>0.359</td>
      <td>0.042</td>
      <td>-0.846</td>
      <td>0.050</td>
    </tr>
    <tr>
      <th>UPRO Buy &amp; Hold</th>
      <td>2015-02-02</td>
      <td>2026-12-09</td>
      <td>0.357</td>
      <td>0.528</td>
      <td>0.676</td>
      <td>0.240</td>
      <td>-0.768</td>
      <td>0.312</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2015-02-02</td>
      <td>2026-12-09</td>
      <td>0.275</td>
      <td>0.522</td>
      <td>0.527</td>
      <td>0.145</td>
      <td>-0.773</td>
      <td>0.188</td>
    </tr>
  </tbody>
</table>
</div>


### Variance Drag

Here we run the same analysis as we did with the 2x portfolio. Variance drag scales with the square of leverage, so the 3x funds should be losing roughly twice as much to the path as the 2x funds did.


```python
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
```


Table 14: Leveraged Stock 3x, Variance Drag



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Arithmetic Mean</th>
      <th>CAGR (Geometric)</th>
      <th>Volatility</th>
      <th>Variance Drag</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>0.126</td>
      <td>0.090</td>
      <td>0.281</td>
      <td>0.036</td>
    </tr>
    <tr>
      <th>EDC Buy &amp; Hold</th>
      <td>0.163</td>
      <td>-0.039</td>
      <td>0.631</td>
      <td>0.202</td>
    </tr>
    <tr>
      <th>EURL Buy &amp; Hold</th>
      <td>0.198</td>
      <td>0.042</td>
      <td>0.552</td>
      <td>0.156</td>
    </tr>
    <tr>
      <th>UPRO Buy &amp; Hold</th>
      <td>0.357</td>
      <td>0.240</td>
      <td>0.528</td>
      <td>0.117</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>0.275</td>
      <td>0.145</td>
      <td>0.522</td>
      <td>0.130</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

The observations that we made above for the 2x funds are amplified here. EDC loses 20.2% a year to variance drag, turning an arithmetic mean of 16% into a compounded return of -4%, with a max drawdown of 87.0%. EURL loses 15.7% and UPRO 11.7%. The equal weight portfolio's drag is 13.0%, about 2.8 times the 2x portfolio's 4.6%. The trend model cuts its drag to 3.6%, a saving of 9.4% per year, while giving up 14.8% of arithmetic return (12.6% against 27.4%). It compounded at 9.0% against equal weight's 14.4%, and its Sharpe ratio fell from 0.525 to 0.449, but the max drawdown fell from 77.3% to 42.7% and the MAR ratio improved from 0.187 to 0.212.

Interestingly , the model gets more efficient as leverage rises. At 3x it saved 9.4% of drag for 14.8% of forgone return, where at 2x it saved 3.0% for 11.4%. Keep in mind that the two portfolios cover different years and hold a different European fund, so this is a rough comparison.

### Charts


```python
leveraged_3x.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_82_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_82_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_82_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_82_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_82_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_82_5.png)
    


## Portfolio 7: Permanent Portfolio

### Funds

Portfolio #7 is Harry Browne's permanent portfolio in ETF form, following the mapping laid out in the [permanent portfolio post](/posts/harry-browne-permanent-portfolio/) with two substitutions:

* **IWV** — iShares Russell 3000 ETF, for prosperity
* **AGG** — iShares Core U.S. Aggregate Bond ETF, for deflation
* **IAU** — iShares Gold Trust, for inflation
* **BIL** — SPDR Bloomberg 1-3 Month T-Bill ETF, for recession

The first substitution is the equity sleeve, where IWV (the Russell 3000) replaces IVV (the S&P 500) to match the other portfolios in this post and hold the whole U.S. stock market rather than just large caps.

The second substitution is the bond sleeve. Browne's own specification calls for long dated Treasuries, and the permanent portfolio post used IEF, the 7-10 year Treasury fund. AGG is a broader instrument, and includes the whole investment grade U.S. bond market, Treasuries alongside agency, mortgage backed, and corporate debt. It is the more realistic holding for most people, since it is the fund sitting inside many target date and robo allocations, but it is a weaker deflation hedge than long Treasuries on their own.

Browne's design holds 25% in each and rebalances back to those weights, on the reasoning that whatever the economy does, one of the four will be doing well enough to carry the other three. That makes it the interesting case for a different reason than the leveraged funds. If the trend model's value comes from timing, it should help here as much as anywhere. If it comes mostly from diversification, then a portfolio that is already diversified by construction has little left for the model to add, and the overlay will mostly cost return over the long-term.

One small quirk worth flagging with regard to BIL. BIL is a T-bill fund, so its adjusted close rises almost monotonically and it will be above every moving average in the grid nearly all of the time. Its signal will sit near 1.0, which means the model will hold its full 25% allocation to BIL more or less permanently. In effect the portfolio ends up with two cash sleeves, with BIL, held deliberately, and the model's own unallocated remainder held in cash. Both earn approximately the bill rate, so the economics are close to identical, but it does mean the risk assets are capped at 75% of the portfolio before the trend signal has implemented any weightings at all.


```python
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
```

### Results


```python
permanent.report_stats(table_number)
```


Table 15: Permanent Portfolio, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>AGG</th>
      <td>2003-09-29</td>
      <td>5837</td>
    </tr>
    <tr>
      <th>BIL</th>
      <td>2007-05-30</td>
      <td>4915</td>
    </tr>
    <tr>
      <th>IAU</th>
      <td>2005-01-28</td>
      <td>5501</td>
    </tr>
    <tr>
      <th>IWV</th>
      <td>2000-05-26</td>
      <td>6674</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2008-05-30
    Backtest end date:   2026-12-09
    Trading days: 4662, rebalances: 223
    Total transaction costs: $552.27
    Average percentage invested: 68.0%
    Total interest earned on cash balance: $1,065.52
    Total interest paid on borrowing: $0.00
    Net interest: $1,065.52
    Days spent borrowing: 0 of 4,662 trading days (0.0%)
    Final portfolio value: $25,046.41



Table 16: Permanent Portfolio, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2008-06-02</td>
      <td>2026-12-09</td>
      <td>0.051</td>
      <td>0.048</td>
      <td>1.056</td>
      <td>0.051</td>
      <td>-0.069</td>
      <td>0.735</td>
    </tr>
    <tr>
      <th>AGG Buy &amp; Hold</th>
      <td>2008-06-02</td>
      <td>2026-12-09</td>
      <td>0.029</td>
      <td>0.054</td>
      <td>0.527</td>
      <td>0.027</td>
      <td>-0.184</td>
      <td>0.149</td>
    </tr>
    <tr>
      <th>BIL Buy &amp; Hold</th>
      <td>2008-06-02</td>
      <td>2026-12-09</td>
      <td>0.013</td>
      <td>0.005</td>
      <td>2.863</td>
      <td>0.013</td>
      <td>-0.008</td>
      <td>1.687</td>
    </tr>
    <tr>
      <th>IAU Buy &amp; Hold</th>
      <td>2008-06-02</td>
      <td>2026-12-09</td>
      <td>0.093</td>
      <td>0.182</td>
      <td>0.513</td>
      <td>0.080</td>
      <td>-0.451</td>
      <td>0.177</td>
    </tr>
    <tr>
      <th>IWV Buy &amp; Hold</th>
      <td>2008-06-02</td>
      <td>2026-12-09</td>
      <td>0.124</td>
      <td>0.200</td>
      <td>0.622</td>
      <td>0.110</td>
      <td>-0.515</td>
      <td>0.213</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2008-06-02</td>
      <td>2026-12-09</td>
      <td>0.071</td>
      <td>0.089</td>
      <td>0.803</td>
      <td>0.070</td>
      <td>-0.172</td>
      <td>0.407</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

The trend version compounded at 5.1% with 4.8% volatility, a 6.9% max drawdown, a Sharpe of 1.052, and a MAR of 0.730, the strongest risk-adjusted numbers in this post. Against equal weight, Sharpe rose from 0.821, MAR rose from 0.425, and the max drawdown improved by 9.8 points from 16.7%. It cost 2.0 points of CAGR, 5.1% against 7.1%. On average, the model was 68.4% invested.

This is the best behaved portfolio (from a risk standpoint) in the post by a wide margin, and a good deal of that is the assets rather than the model. The passive version of the same four funds already had a higher Sharpe and a smaller drawdown than any other benchmark in the post, so Browne's construction, not the moving averages, is why this portfolio excels the way it does. As we mentioned above, given the dual cash allocation, there was also less risk available to remove. The BIL quirk flagged above performed as expected. Its signal sat near 1.0 throughout, so the model held its full 25% allocation in bills almost permanently, and some of the low volatility is that structural cash position rather than active de-risking. That also explains the modest return, since a portfolio holding a quarter in T-bills plus more in model cash is going to struggle to do better. On the measure Browne actually cared about, surviving anything without a catastrophic loss, a 6.9% max drawdown across a sample containing the financial crisis, 2020, and 2022 is a remarkable number.

### Charts


```python
permanent.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_92_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_92_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_92_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_92_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_92_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_92_5.png)
    


## Portfolio 8: Modified Permanent Portfolio

### Funds

For portfolio #8, we start with Harry Browne's permanent portfolio from #7 above, and modify it slightly.

* **IWV** — iShares Russell 3000 ETF, for prosperity
* **EFA** — iShares MSCI EAFE ETF, for international diversification
* **EEM** — iShares MSCI Emerging Markets ETF, for international diversification beyond developed markets
* **AGG** — iShares Core U.S. Aggregate Bond ETF, for deflation
* **GLD** — SPDR Gold Shares, for inflation

This modification adds exposure to emerging markets through EEM, complementing the developed international exposure provided by EFA. It retains the original permanent portfolio's focus on U.S. equities, bonds, and gold, while slightly broadening the international equity allocation, and increasing the overall risk profile. We'll also add 2.0x leverage, to take advantage of the trends when they are in our favor, but understanding that we will likely experience higher drawdows as a result.


```python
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
```

### Results


```python
mod_permanent.report_stats(table_number)
```


Table 17: Modified Permanent Portfolio 2x, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>AGG</th>
      <td>2003-09-29</td>
      <td>5837</td>
    </tr>
    <tr>
      <th>EEM</th>
      <td>2003-04-14</td>
      <td>5953</td>
    </tr>
    <tr>
      <th>EFA</th>
      <td>2001-08-27</td>
      <td>6359</td>
    </tr>
    <tr>
      <th>GLD</th>
      <td>2004-11-18</td>
      <td>5549</td>
    </tr>
    <tr>
      <th>IWV</th>
      <td>2000-05-26</td>
      <td>6674</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2005-11-30
    Backtest end date:   2026-12-09
    Trading days: 5289, rebalances: 253
    Total transaction costs: $3,565.81
    Average percentage invested: 136.6%
    Total interest earned on cash balance: $1,573.85
    Total interest paid on borrowing: $15,659.51
    Net interest: $-14,085.66
    Days spent borrowing: 3,729 of 5,289 trading days (70.5%)
    Final portfolio value: $89,574.54



Table 18: Modified Permanent Portfolio 2x, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2005-12-01</td>
      <td>2026-12-09</td>
      <td>0.119</td>
      <td>0.168</td>
      <td>0.706</td>
      <td>0.110</td>
      <td>-0.242</td>
      <td>0.455</td>
    </tr>
    <tr>
      <th>AGG Buy &amp; Hold</th>
      <td>2005-12-01</td>
      <td>2026-12-09</td>
      <td>0.031</td>
      <td>0.053</td>
      <td>0.593</td>
      <td>0.030</td>
      <td>-0.184</td>
      <td>0.165</td>
    </tr>
    <tr>
      <th>EEM Buy &amp; Hold</th>
      <td>2005-12-01</td>
      <td>2026-12-09</td>
      <td>0.095</td>
      <td>0.280</td>
      <td>0.339</td>
      <td>0.057</td>
      <td>-0.664</td>
      <td>0.086</td>
    </tr>
    <tr>
      <th>EFA Buy &amp; Hold</th>
      <td>2005-12-01</td>
      <td>2026-12-09</td>
      <td>0.079</td>
      <td>0.212</td>
      <td>0.374</td>
      <td>0.058</td>
      <td>-0.610</td>
      <td>0.096</td>
    </tr>
    <tr>
      <th>GLD Buy &amp; Hold</th>
      <td>2005-12-01</td>
      <td>2026-12-09</td>
      <td>0.111</td>
      <td>0.186</td>
      <td>0.598</td>
      <td>0.099</td>
      <td>-0.456</td>
      <td>0.216</td>
    </tr>
    <tr>
      <th>IWV Buy &amp; Hold</th>
      <td>2005-12-01</td>
      <td>2026-12-09</td>
      <td>0.118</td>
      <td>0.194</td>
      <td>0.609</td>
      <td>0.104</td>
      <td>-0.556</td>
      <td>0.188</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2005-12-01</td>
      <td>2026-12-09</td>
      <td>0.084</td>
      <td>0.139</td>
      <td>0.602</td>
      <td>0.077</td>
      <td>-0.392</td>
      <td>0.196</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

The high point here is the volatility statistic, which at just under 17% pushes the Sharpe ratio in line with the "all stock" portfolio, but compounds at 11% and nearly matches the returns of the more aggressive 2x levered "all stock" portfolio. The drawdowns remain moderate at 24%, in line with what an investor could handle comfortably, and the overall risk-adjusted performance is quite strong given the leverage employed. And that 24% drawdown? It occured in 2006.

This portfolio largely mitigates the losses during the GFC, COVID, and the 2022 bear market. The combination of diversified asset classes and trend-following signals helps to reduce exposure during market downturns, while still capturing upside during favorable market conditions.

### Charts


```python
mod_permanent.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_102_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_102_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_102_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_102_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_102_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_102_5.png)
    


## Portfolio 9: S&P 500 Sectors

### Funds

The final set of portfolios decompose the S&P 500 into its component sectors as separate funds, using State Street's Select Sector SPDRs. The complication is that the sector structure itself has changed twice, so the fund list has two versions with very different histories.

State Street launched nine Select Sector SPDRs in December 1998, spanning the entire index. Telecommunications, which GICS treated as its own sector, was folded into the technology fund rather than given one of its own. In September 2016 real estate was carved out of financials, and XLRE launched ahead of that change in October 2015. In September 2018 communication services was created out of telecom plus pieces of technology and consumer discretionary, and XLC launched in June 2018.

That gives us the following set of portfolios:

* **The original nine** — XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY. Complete coverage of the index from December 1998 until September 2016, and after the warm-up the backtest runs from December 1999, nearly twenty-seven years. Once real estate left financials in 2016, this portfolio stopped holding it, roughly two to three percent of the index.
* **All eleven** — the nine plus XLRE and XLC. This is the current sector structure, but XLC's June 2018 inception pushes the backtest start to June 2019, giving barely seven years of usable history.

### The Original Nine


```python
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
```

#### Results


```python
sectors_9.report_stats(table_number)
```


Table 19: Nine Sectors, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>XLB</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLE</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLF</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLI</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLK</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLP</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLU</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLV</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLY</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 1999-12-31
    Backtest end date:   2026-12-09
    Trading days: 6776, rebalances: 324
    Total transaction costs: $1,735.27
    Average percentage invested: 68.9%
    Total interest earned on cash balance: $4,539.18
    Total interest paid on borrowing: $0.00
    Net interest: $4,539.18
    Days spent borrowing: 0 of 6,776 trading days (0.0%)
    Final portfolio value: $57,346.18



Table 20: Nine Sectors, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.070</td>
      <td>0.096</td>
      <td>0.722</td>
      <td>0.067</td>
      <td>-0.138</td>
      <td>0.486</td>
    </tr>
    <tr>
      <th>XLB Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.100</td>
      <td>0.235</td>
      <td>0.427</td>
      <td>0.075</td>
      <td>-0.598</td>
      <td>0.126</td>
    </tr>
    <tr>
      <th>XLE Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.125</td>
      <td>0.287</td>
      <td>0.434</td>
      <td>0.087</td>
      <td>-0.713</td>
      <td>0.122</td>
    </tr>
    <tr>
      <th>XLF Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.099</td>
      <td>0.282</td>
      <td>0.351</td>
      <td>0.061</td>
      <td>-0.827</td>
      <td>0.074</td>
    </tr>
    <tr>
      <th>XLI Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.105</td>
      <td>0.212</td>
      <td>0.495</td>
      <td>0.086</td>
      <td>-0.623</td>
      <td>0.138</td>
    </tr>
    <tr>
      <th>XLK Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.112</td>
      <td>0.261</td>
      <td>0.427</td>
      <td>0.081</td>
      <td>-0.820</td>
      <td>0.098</td>
    </tr>
    <tr>
      <th>XLP Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.086</td>
      <td>0.150</td>
      <td>0.576</td>
      <td>0.078</td>
      <td>-0.359</td>
      <td>0.217</td>
    </tr>
    <tr>
      <th>XLU Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.095</td>
      <td>0.192</td>
      <td>0.495</td>
      <td>0.080</td>
      <td>-0.523</td>
      <td>0.152</td>
    </tr>
    <tr>
      <th>XLV Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.097</td>
      <td>0.178</td>
      <td>0.546</td>
      <td>0.085</td>
      <td>-0.392</td>
      <td>0.216</td>
    </tr>
    <tr>
      <th>XLY Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.112</td>
      <td>0.227</td>
      <td>0.495</td>
      <td>0.090</td>
      <td>-0.590</td>
      <td>0.153</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.094</td>
      <td>0.179</td>
      <td>0.525</td>
      <td>0.081</td>
      <td>-0.522</td>
      <td>0.155</td>
    </tr>
  </tbody>
</table>
</div>


#### Charts


```python
sectors_9.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_111_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_111_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_111_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_111_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_111_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_111_5.png)
    


### Eleven Sectors


```python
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
```

#### Results


```python
sectors_11.report_stats(table_number)
```


Table 21: Eleven Sectors, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>XLB</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLC</th>
      <td>2018-06-19</td>
      <td>2131</td>
    </tr>
    <tr>
      <th>XLE</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLF</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLI</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLK</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLP</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLRE</th>
      <td>2015-10-08</td>
      <td>2809</td>
    </tr>
    <tr>
      <th>XLU</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLV</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLY</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 2019-06-28
    Backtest end date:   2026-12-09
    Trading days: 1873, rebalances: 90
    Total transaction costs: $289.43
    Average percentage invested: 70.6%
    Total interest earned on cash balance: $949.35
    Total interest paid on borrowing: $0.00
    Net interest: $949.35
    Days spent borrowing: 0 of 1,873 trading days (0.0%)
    Final portfolio value: $17,531.45



Table 22: Eleven Sectors, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.080</td>
      <td>0.095</td>
      <td>0.845</td>
      <td>0.079</td>
      <td>-0.126</td>
      <td>0.625</td>
    </tr>
    <tr>
      <th>XLB Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.121</td>
      <td>0.223</td>
      <td>0.543</td>
      <td>0.101</td>
      <td>-0.371</td>
      <td>0.272</td>
    </tr>
    <tr>
      <th>XLC Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.145</td>
      <td>0.224</td>
      <td>0.646</td>
      <td>0.127</td>
      <td>-0.467</td>
      <td>0.272</td>
    </tr>
    <tr>
      <th>XLE Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.189</td>
      <td>0.327</td>
      <td>0.577</td>
      <td>0.144</td>
      <td>-0.609</td>
      <td>0.237</td>
    </tr>
    <tr>
      <th>XLF Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.142</td>
      <td>0.237</td>
      <td>0.599</td>
      <td>0.121</td>
      <td>-0.429</td>
      <td>0.281</td>
    </tr>
    <tr>
      <th>XLI Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.144</td>
      <td>0.217</td>
      <td>0.662</td>
      <td>0.128</td>
      <td>-0.423</td>
      <td>0.302</td>
    </tr>
    <tr>
      <th>XLK Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.238</td>
      <td>0.279</td>
      <td>0.854</td>
      <td>0.220</td>
      <td>-0.336</td>
      <td>0.656</td>
    </tr>
    <tr>
      <th>XLP Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.100</td>
      <td>0.161</td>
      <td>0.621</td>
      <td>0.091</td>
      <td>-0.245</td>
      <td>0.371</td>
    </tr>
    <tr>
      <th>XLRE Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.083</td>
      <td>0.224</td>
      <td>0.370</td>
      <td>0.059</td>
      <td>-0.388</td>
      <td>0.153</td>
    </tr>
    <tr>
      <th>XLU Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.104</td>
      <td>0.209</td>
      <td>0.495</td>
      <td>0.085</td>
      <td>-0.361</td>
      <td>0.236</td>
    </tr>
    <tr>
      <th>XLV Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.125</td>
      <td>0.177</td>
      <td>0.703</td>
      <td>0.115</td>
      <td>-0.284</td>
      <td>0.405</td>
    </tr>
    <tr>
      <th>XLY Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.129</td>
      <td>0.245</td>
      <td>0.527</td>
      <td>0.104</td>
      <td>-0.397</td>
      <td>0.263</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2019-07-01</td>
      <td>2026-12-09</td>
      <td>0.133</td>
      <td>0.184</td>
      <td>0.721</td>
      <td>0.123</td>
      <td>-0.356</td>
      <td>0.345</td>
    </tr>
  </tbody>
</table>
</div>


#### Charts


```python
sectors_11.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_117_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_117_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_117_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_117_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_117_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_117_5.png)
    


### Combined Sectors

This run combines the two above. It trades the original nine sectors from the start, and folds in XLRE and XLC as each one's signal has a full 12 months of history, at which point the allocation is split evenly across 10 and then 11 funds. The equal weight buy and hold benchmark does the same, rebalancing once to equal weight on each fold in date and holding in between. This is a slight difference from a pure buy and hold approach - but is the cleanest way to pull in the additional two funds without completelty rewriting the benchmark.


```python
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
```

#### Results


```python
sectors_combined.report_stats(table_number)
```


Table 23: Combined Sectors, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>XLB</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLC</th>
      <td>2018-06-19</td>
      <td>2131</td>
    </tr>
    <tr>
      <th>XLE</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLF</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLI</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLK</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLP</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLRE</th>
      <td>2015-10-08</td>
      <td>2809</td>
    </tr>
    <tr>
      <th>XLU</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLV</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLY</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 1999-12-31
    Backtest end date:   2026-12-09
    Trading days: 6776, rebalances: 324
    Total transaction costs: $1,743.09
    Average percentage invested: 68.7%
    Total interest earned on cash balance: $4,626.60
    Total interest paid on borrowing: $0.00
    Net interest: $4,626.60
    Days spent borrowing: 0 of 6,776 trading days (0.0%)
    Final portfolio value: $57,174.16



Table 24: Combined Sectors, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.069</td>
      <td>0.095</td>
      <td>0.727</td>
      <td>0.067</td>
      <td>-0.138</td>
      <td>0.485</td>
    </tr>
    <tr>
      <th>XLB Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.100</td>
      <td>0.235</td>
      <td>0.427</td>
      <td>0.075</td>
      <td>-0.598</td>
      <td>0.126</td>
    </tr>
    <tr>
      <th>XLC Buy &amp; Hold</th>
      <td>2019-06-03</td>
      <td>2026-12-09</td>
      <td>0.150</td>
      <td>0.224</td>
      <td>0.669</td>
      <td>0.133</td>
      <td>-0.467</td>
      <td>0.284</td>
    </tr>
    <tr>
      <th>XLE Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.125</td>
      <td>0.287</td>
      <td>0.434</td>
      <td>0.087</td>
      <td>-0.713</td>
      <td>0.122</td>
    </tr>
    <tr>
      <th>XLF Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.099</td>
      <td>0.282</td>
      <td>0.351</td>
      <td>0.061</td>
      <td>-0.827</td>
      <td>0.074</td>
    </tr>
    <tr>
      <th>XLI Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.105</td>
      <td>0.212</td>
      <td>0.495</td>
      <td>0.086</td>
      <td>-0.623</td>
      <td>0.138</td>
    </tr>
    <tr>
      <th>XLK Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.112</td>
      <td>0.261</td>
      <td>0.427</td>
      <td>0.081</td>
      <td>-0.820</td>
      <td>0.098</td>
    </tr>
    <tr>
      <th>XLP Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.086</td>
      <td>0.150</td>
      <td>0.576</td>
      <td>0.078</td>
      <td>-0.359</td>
      <td>0.217</td>
    </tr>
    <tr>
      <th>XLRE Buy &amp; Hold</th>
      <td>2016-10-03</td>
      <td>2026-12-09</td>
      <td>0.084</td>
      <td>0.204</td>
      <td>0.414</td>
      <td>0.065</td>
      <td>-0.388</td>
      <td>0.168</td>
    </tr>
    <tr>
      <th>XLU Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.095</td>
      <td>0.192</td>
      <td>0.495</td>
      <td>0.080</td>
      <td>-0.523</td>
      <td>0.152</td>
    </tr>
    <tr>
      <th>XLV Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.097</td>
      <td>0.178</td>
      <td>0.546</td>
      <td>0.085</td>
      <td>-0.392</td>
      <td>0.216</td>
    </tr>
    <tr>
      <th>XLY Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.112</td>
      <td>0.227</td>
      <td>0.495</td>
      <td>0.090</td>
      <td>-0.590</td>
      <td>0.153</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.096</td>
      <td>0.180</td>
      <td>0.533</td>
      <td>0.083</td>
      <td>-0.522</td>
      <td>0.159</td>
    </tr>
  </tbody>
</table>
</div>


#### Discussion

Over twenty-seven years, the combined sector model compounded at 6.7% against the benchmark's 8.1%, giving up 1.4 points per year, while cutting volatility from 17.9% to 9.6%, lifting Sharpe from 0.525 to 0.723, raising MAR from 0.155 to 0.487, and reducing the max drawdown from 52.2% to 13.8%. Two sectors individually lost more than 80%, XLF at 82.7% and XLK at 82.0% - losses that are completedly mitigated with trend following. In the annual table, the model beat its benchmark in only seven years out of twenty-seven (2001, 2002, 2008, 2009, 2011, 2014, and 2018). Its worst years relative to the benchmark were 2019 (-15.5 points), 2010 (-13.4), and 2023 (-9.9), while in 2020 it trailed by only 3.2 points (7.2% against 10.4%). The eleven sector run, starting in July 2019, compounded at 7.9% against 12.2%, giving up 4.3 points, the largest shortfall among the unlevered portfolios, while still improving Sharpe from 0.719 to 0.848, MAR from 0.343 to 0.627, and the max drawdown from 35.6% to 12.6%.

A model that averages roughly 70% invested cannot keep up with a benchmark that is always fully invested, so it trails in strong up years and recoveries, when it has just de-risked and only re-risks on a monthly schedule. It earns that back in sustained declines like 2002 and 2008, where exposure stays low for a year or more. What it does not do is whipsaw - a signal computed on month end closes did not round-trip through the COVID crash, so a V-shaped decline cost a few points of lag rather than a catastrophe. There is timing luck at play here as well. The eleven sector run has no grinding bear market to recoup anything in, and it contains XLK compounding at 21.7%, so holding cash cost performance without any benefit; even so, it improved every measure but return.

#### Charts


```python
sectors_combined.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_126_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_126_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_126_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_126_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_126_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_126_5.png)
    


#### Leverage

Now that we have the combined sector portfolio, let's apply the leverage analysis. We'll use a range of leverage multiples to see how the portfolio performs under different levels of leverage.


```python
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
```


```python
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
```


Table 25: Combined Sectors, Portfolio Level Leverage Sweep



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Leverage</th>
      <th>Mean Gross Exposure</th>
      <th>Days Borrowing</th>
      <th>CAGR</th>
      <th>Volatility</th>
      <th>Sharpe</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
      <th>Interest Earned</th>
      <th>Interest Paid</th>
      <th>Final Value</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1.000</td>
      <td>0.687</td>
      <td>0.000</td>
      <td>0.067</td>
      <td>0.095</td>
      <td>0.727</td>
      <td>-0.138</td>
      <td>0.485</td>
      <td>4626.600</td>
      <td>-0.000</td>
      <td>57174.160</td>
    </tr>
    <tr>
      <th>1</th>
      <td>1.250</td>
      <td>0.858</td>
      <td>0.465</td>
      <td>0.077</td>
      <td>0.119</td>
      <td>0.679</td>
      <td>-0.184</td>
      <td>0.417</td>
      <td>3352.528</td>
      <td>-1884.015</td>
      <td>72966.553</td>
    </tr>
    <tr>
      <th>2</th>
      <td>1.500</td>
      <td>1.029</td>
      <td>0.629</td>
      <td>0.085</td>
      <td>0.144</td>
      <td>0.642</td>
      <td>-0.237</td>
      <td>0.360</td>
      <td>2736.807</td>
      <td>-6592.549</td>
      <td>90150.376</td>
    </tr>
    <tr>
      <th>3</th>
      <td>1.750</td>
      <td>1.200</td>
      <td>0.715</td>
      <td>0.093</td>
      <td>0.168</td>
      <td>0.615</td>
      <td>-0.287</td>
      <td>0.324</td>
      <td>2481.840</td>
      <td>-13804.733</td>
      <td>109269.926</td>
    </tr>
    <tr>
      <th>4</th>
      <td>2.000</td>
      <td>1.370</td>
      <td>0.757</td>
      <td>0.100</td>
      <td>0.192</td>
      <td>0.594</td>
      <td>-0.335</td>
      <td>0.299</td>
      <td>2335.024</td>
      <td>-23444.814</td>
      <td>130540.190</td>
    </tr>
  </tbody>
</table>
</div>


#### What Leverage Does

Table 44 illustrates the results of the leverage sweep. CAGR increases with approximately the square root of the leverage, volatility linearly with the leverage multiple, drawdown roughly 1.25x the leverage multiple, and MAR roughly inversely with leverage. Interestingly, Sharpe ratios remain more stable than the other metrics, and that's the result of the increase in mean return vs the increase in volatility. This behavior aligns with theoretical expectations for leveraged portfolios, where returns scale with leverage but risk measures such as volatility and drawdown increase at higher rates.

With the above in mind, let's run one final portfolio - combined sectors 2x, to give us the details on the 2x leveraged sector portfolio.

## Portfolio 10: Combined Sectors (2.0x Leverage)

### Funds

Here we have the same 11 funds:

* **XLB** — Materials Select Sector SPDR Fund
* **XLC** — Communication Services Select Sector SPDR Fund
* **XLE** — Energy Select Sector SPDR Fund
* **XLF** — Financial Select Sector SPDR Fund
* **XLI** — Industrial Select Sector SPDR Fund
* **XLK** — Technology Select Sector SPDR Fund
* **XLP** — Consumer Staples Select Sector SPDR Fund
* **XLRE** — Real Estate Select Sector SPDR Fund
* **XLU** — Utilities Select Sector SPDR Fund
* **XLV** — Health Care Select Sector SPDR Fund
* **XLY** — Consumer Discretionary Select Sector SPDR Fund


```python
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
```

### Results


```python
sectors_combined_2x.report_stats(table_number)
```


Table 26: Combined Sectors 2x, Fund Inception Dates And Observation Counts



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Inception</th>
      <th>Observations</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>XLB</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLC</th>
      <td>2018-06-19</td>
      <td>2131</td>
    </tr>
    <tr>
      <th>XLE</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLF</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLI</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLK</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLP</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLRE</th>
      <td>2015-10-08</td>
      <td>2809</td>
    </tr>
    <tr>
      <th>XLU</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLV</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
    <tr>
      <th>XLY</th>
      <td>1998-12-22</td>
      <td>7034</td>
    </tr>
  </tbody>
</table>
</div>


    Backtest start date: 1999-12-31
    Backtest end date:   2026-12-09
    Trading days: 6776, rebalances: 324
    Total transaction costs: $6,520.84
    Average percentage invested: 137.0%
    Total interest earned on cash balance: $2,335.03
    Total interest paid on borrowing: $23,444.82
    Net interest: $-21,109.80
    Days spent borrowing: 5,132 of 6,776 trading days (75.7%)
    Final portfolio value: $130,540.29



Table 27: Combined Sectors 2x, Trend Model vs Buy & Hold Summary Statistics



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Data Start Date</th>
      <th>Data End Date</th>
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.114</td>
      <td>0.192</td>
      <td>0.594</td>
      <td>0.100</td>
      <td>-0.335</td>
      <td>0.299</td>
    </tr>
    <tr>
      <th>XLB Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.100</td>
      <td>0.235</td>
      <td>0.427</td>
      <td>0.075</td>
      <td>-0.598</td>
      <td>0.126</td>
    </tr>
    <tr>
      <th>XLC Buy &amp; Hold</th>
      <td>2019-06-03</td>
      <td>2026-12-09</td>
      <td>0.150</td>
      <td>0.224</td>
      <td>0.669</td>
      <td>0.133</td>
      <td>-0.467</td>
      <td>0.284</td>
    </tr>
    <tr>
      <th>XLE Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.125</td>
      <td>0.287</td>
      <td>0.434</td>
      <td>0.087</td>
      <td>-0.713</td>
      <td>0.122</td>
    </tr>
    <tr>
      <th>XLF Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.099</td>
      <td>0.282</td>
      <td>0.351</td>
      <td>0.061</td>
      <td>-0.827</td>
      <td>0.074</td>
    </tr>
    <tr>
      <th>XLI Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.105</td>
      <td>0.212</td>
      <td>0.495</td>
      <td>0.086</td>
      <td>-0.623</td>
      <td>0.138</td>
    </tr>
    <tr>
      <th>XLK Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.112</td>
      <td>0.261</td>
      <td>0.427</td>
      <td>0.081</td>
      <td>-0.820</td>
      <td>0.098</td>
    </tr>
    <tr>
      <th>XLP Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.086</td>
      <td>0.150</td>
      <td>0.576</td>
      <td>0.078</td>
      <td>-0.359</td>
      <td>0.217</td>
    </tr>
    <tr>
      <th>XLRE Buy &amp; Hold</th>
      <td>2016-10-03</td>
      <td>2026-12-09</td>
      <td>0.084</td>
      <td>0.204</td>
      <td>0.414</td>
      <td>0.065</td>
      <td>-0.388</td>
      <td>0.168</td>
    </tr>
    <tr>
      <th>XLU Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.095</td>
      <td>0.192</td>
      <td>0.495</td>
      <td>0.080</td>
      <td>-0.523</td>
      <td>0.152</td>
    </tr>
    <tr>
      <th>XLV Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.097</td>
      <td>0.178</td>
      <td>0.546</td>
      <td>0.085</td>
      <td>-0.392</td>
      <td>0.216</td>
    </tr>
    <tr>
      <th>XLY Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.112</td>
      <td>0.227</td>
      <td>0.495</td>
      <td>0.090</td>
      <td>-0.590</td>
      <td>0.153</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>2000-01-03</td>
      <td>2026-12-09</td>
      <td>0.096</td>
      <td>0.180</td>
      <td>0.533</td>
      <td>0.083</td>
      <td>-0.522</td>
      <td>0.159</td>
    </tr>
  </tbody>
</table>
</div>


### Discussion

In the previous discussion we saw the change in statistics due to leverage, but this gives us a clearer picture of how the 2x leverage impacts the overall portfolio performance, risk, and drawdowns compared to the unlevered version. CAGR increases from 8.3% to 10%,  

### Charts


```python
sectors_combined_2x.report_plots(figure_number)
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_142_0.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_142_1.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_142_2.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_142_3.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_142_4.png)
    



    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_142_5.png)
    


## Comparison

### All Portfolios, Trend Model and Benchmark

The tables below pull all 10 trend models together alongside the equal weighted buy and hold benchmark each one was measured against. Here we are attempting to measure not which row is largest, but which pairs show the biggest gap between the model and its own benchmark.

The samples are not the same, and the start date column is there to keep that visible. They run from 1994 to 2015, a span of twenty-one years in starting points. Only a few portfolios include the dot-com bubble, more include the GFC, and all include COVID and the 2022 bear market.


```python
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
```


Table 28: All Portfolios Side By Side, Trend Model vs Buy & Hold



<style type="text/css">
</style>
<table id="T_d7b5a">
  <thead>
    <tr>
      <th id="T_d7b5a_level0_col0" class="col_heading level0 col0" >Portfolio</th>
      <th id="T_d7b5a_level0_col1" class="col_heading level0 col1" >Series</th>
      <th id="T_d7b5a_level0_col2" class="col_heading level0 col2" >Start</th>
      <th id="T_d7b5a_level0_col3" class="col_heading level0 col3" >Funds</th>
      <th id="T_d7b5a_level0_col4" class="col_heading level0 col4" >Mean Return</th>
      <th id="T_d7b5a_level0_col5" class="col_heading level0 col5" >CAGR</th>
      <th id="T_d7b5a_level0_col6" class="col_heading level0 col6" >Volatility</th>
      <th id="T_d7b5a_level0_col7" class="col_heading level0 col7" >Sharpe</th>
      <th id="T_d7b5a_level0_col8" class="col_heading level0 col8" >Max Drawdown</th>
      <th id="T_d7b5a_level0_col9" class="col_heading level0 col9" >MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td id="T_d7b5a_row0_col0" class="data row0 col0" >Diversified</td>
      <td id="T_d7b5a_row0_col1" class="data row0 col1" >Trend Model</td>
      <td id="T_d7b5a_row0_col2" class="data row0 col2" >2008-04-30</td>
      <td id="T_d7b5a_row0_col3" class="data row0 col3" >10</td>
      <td id="T_d7b5a_row0_col4" class="data row0 col4" >0.049046</td>
      <td id="T_d7b5a_row0_col5" class="data row0 col5" >0.048411</td>
      <td id="T_d7b5a_row0_col6" class="data row0 col6" >0.059419</td>
      <td id="T_d7b5a_row0_col7" class="data row0 col7" >0.825420</td>
      <td id="T_d7b5a_row0_col8" class="data row0 col8" >-0.075681</td>
      <td id="T_d7b5a_row0_col9" class="data row0 col9" >0.639671</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row1_col0" class="data row1 col0" >Diversified</td>
      <td id="T_d7b5a_row1_col1" class="data row1 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row1_col2" class="data row1 col2" >2008-04-30</td>
      <td id="T_d7b5a_row1_col3" class="data row1 col3" >10</td>
      <td id="T_d7b5a_row1_col4" class="data row1 col4" >0.057257</td>
      <td id="T_d7b5a_row1_col5" class="data row1 col5" >0.053353</td>
      <td id="T_d7b5a_row1_col6" class="data row1 col6" >0.102638</td>
      <td id="T_d7b5a_row1_col7" class="data row1 col7" >0.557855</td>
      <td id="T_d7b5a_row1_col8" class="data row1 col8" >-0.330029</td>
      <td id="T_d7b5a_row1_col9" class="data row1 col9" >0.161662</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row2_col0" class="data row2 col0" >S&P 500</td>
      <td id="T_d7b5a_row2_col1" class="data row2 col1" >Trend Model</td>
      <td id="T_d7b5a_row2_col2" class="data row2 col2" >1994-01-31</td>
      <td id="T_d7b5a_row2_col3" class="data row2 col3" >1</td>
      <td id="T_d7b5a_row2_col4" class="data row2 col4" >0.095106</td>
      <td id="T_d7b5a_row2_col5" class="data row2 col5" >0.092008</td>
      <td id="T_d7b5a_row2_col6" class="data row2 col6" >0.118772</td>
      <td id="T_d7b5a_row2_col7" class="data row2 col7" >0.800749</td>
      <td id="T_d7b5a_row2_col8" class="data row2 col8" >-0.201017</td>
      <td id="T_d7b5a_row2_col9" class="data row2 col9" >0.457712</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row3_col0" class="data row3 col0" >S&P 500</td>
      <td id="T_d7b5a_row3_col1" class="data row3 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row3_col2" class="data row3 col2" >1994-01-31</td>
      <td id="T_d7b5a_row3_col3" class="data row3 col3" >1</td>
      <td id="T_d7b5a_row3_col4" class="data row3 col4" >0.117834</td>
      <td id="T_d7b5a_row3_col5" class="data row3 col5" >0.105387</td>
      <td id="T_d7b5a_row3_col6" class="data row3 col6" >0.187675</td>
      <td id="T_d7b5a_row3_col7" class="data row3 col7" >0.627864</td>
      <td id="T_d7b5a_row3_col8" class="data row3 col8" >-0.551894</td>
      <td id="T_d7b5a_row3_col9" class="data row3 col9" >0.190955</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row4_col0" class="data row4 col0" >All Stock</td>
      <td id="T_d7b5a_row4_col1" class="data row4 col1" >Trend Model</td>
      <td id="T_d7b5a_row4_col2" class="data row4 col2" >2004-04-30</td>
      <td id="T_d7b5a_row4_col3" class="data row4 col3" >3</td>
      <td id="T_d7b5a_row4_col4" class="data row4 col4" >0.085027</td>
      <td id="T_d7b5a_row4_col5" class="data row4 col5" >0.080876</td>
      <td id="T_d7b5a_row4_col6" class="data row4 col6" >0.120268</td>
      <td id="T_d7b5a_row4_col7" class="data row4 col7" >0.706979</td>
      <td id="T_d7b5a_row4_col8" class="data row4 col8" >-0.171068</td>
      <td id="T_d7b5a_row4_col9" class="data row4 col9" >0.472775</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row5_col0" class="data row5 col0" >All Stock</td>
      <td id="T_d7b5a_row5_col1" class="data row5 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row5_col2" class="data row5 col2" >2004-04-30</td>
      <td id="T_d7b5a_row5_col3" class="data row5 col3" >3</td>
      <td id="T_d7b5a_row5_col4" class="data row5 col4" >0.105871</td>
      <td id="T_d7b5a_row5_col5" class="data row5 col5" >0.085085</td>
      <td id="T_d7b5a_row5_col6" class="data row5 col6" >0.220016</td>
      <td id="T_d7b5a_row5_col7" class="data row5 col7" >0.481199</td>
      <td id="T_d7b5a_row5_col8" class="data row5 col8" >-0.600789</td>
      <td id="T_d7b5a_row5_col9" class="data row5 col9" >0.141623</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row6_col0" class="data row6 col0" >All Stock 2x</td>
      <td id="T_d7b5a_row6_col1" class="data row6 col1" >Trend Model</td>
      <td id="T_d7b5a_row6_col2" class="data row6 col2" >2004-04-30</td>
      <td id="T_d7b5a_row6_col3" class="data row6 col3" >3</td>
      <td id="T_d7b5a_row6_col4" class="data row6 col4" >0.148434</td>
      <td id="T_d7b5a_row6_col5" class="data row6 col5" >0.126125</td>
      <td id="T_d7b5a_row6_col6" class="data row6 col6" >0.243077</td>
      <td id="T_d7b5a_row6_col7" class="data row6 col7" >0.610645</td>
      <td id="T_d7b5a_row6_col8" class="data row6 col8" >-0.324307</td>
      <td id="T_d7b5a_row6_col9" class="data row6 col9" >0.388905</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row7_col0" class="data row7 col0" >All Stock 2x</td>
      <td id="T_d7b5a_row7_col1" class="data row7 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row7_col2" class="data row7 col2" >2004-04-30</td>
      <td id="T_d7b5a_row7_col3" class="data row7 col3" >3</td>
      <td id="T_d7b5a_row7_col4" class="data row7 col4" >0.105871</td>
      <td id="T_d7b5a_row7_col5" class="data row7 col5" >0.085085</td>
      <td id="T_d7b5a_row7_col6" class="data row7 col6" >0.220016</td>
      <td id="T_d7b5a_row7_col7" class="data row7 col7" >0.481199</td>
      <td id="T_d7b5a_row7_col8" class="data row7 col8" >-0.600789</td>
      <td id="T_d7b5a_row7_col9" class="data row7 col9" >0.141623</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row8_col0" class="data row8 col0" >Leveraged Stock 2x</td>
      <td id="T_d7b5a_row8_col1" class="data row8 col1" >Trend Model</td>
      <td id="T_d7b5a_row8_col2" class="data row8 col2" >2010-06-30</td>
      <td id="T_d7b5a_row8_col3" class="data row8 col3" >3</td>
      <td id="T_d7b5a_row8_col4" class="data row8 col4" >0.099917</td>
      <td id="T_d7b5a_row8_col5" class="data row8 col5" >0.084264</td>
      <td id="T_d7b5a_row8_col6" class="data row8 col6" >0.194534</td>
      <td id="T_d7b5a_row8_col7" class="data row8 col7" >0.513623</td>
      <td id="T_d7b5a_row8_col8" class="data row8 col8" >-0.280568</td>
      <td id="T_d7b5a_row8_col9" class="data row8 col9" >0.300332</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row9_col0" class="data row9 col0" >Leveraged Stock 2x</td>
      <td id="T_d7b5a_row9_col1" class="data row9 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row9_col2" class="data row9 col2" >2010-06-30</td>
      <td id="T_d7b5a_row9_col3" class="data row9 col3" >3</td>
      <td id="T_d7b5a_row9_col4" class="data row9 col4" >0.214350</td>
      <td id="T_d7b5a_row9_col5" class="data row9 col5" >0.167977</td>
      <td id="T_d7b5a_row9_col6" class="data row9 col6" >0.341908</td>
      <td id="T_d7b5a_row9_col7" class="data row9 col7" >0.626921</td>
      <td id="T_d7b5a_row9_col8" class="data row9 col8" >-0.586581</td>
      <td id="T_d7b5a_row9_col9" class="data row9 col9" >0.286366</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row10_col0" class="data row10 col0" >Leveraged Stock 3x</td>
      <td id="T_d7b5a_row10_col1" class="data row10 col1" >Trend Model</td>
      <td id="T_d7b5a_row10_col2" class="data row10 col2" >2015-01-30</td>
      <td id="T_d7b5a_row10_col3" class="data row10 col3" >3</td>
      <td id="T_d7b5a_row10_col4" class="data row10 col4" >0.126128</td>
      <td id="T_d7b5a_row10_col5" class="data row10 col5" >0.090259</td>
      <td id="T_d7b5a_row10_col6" class="data row10 col6" >0.280651</td>
      <td id="T_d7b5a_row10_col7" class="data row10 col7" >0.449412</td>
      <td id="T_d7b5a_row10_col8" class="data row10 col8" >-0.426714</td>
      <td id="T_d7b5a_row10_col9" class="data row10 col9" >0.211522</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row11_col0" class="data row11 col0" >Leveraged Stock 3x</td>
      <td id="T_d7b5a_row11_col1" class="data row11 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row11_col2" class="data row11 col2" >2015-01-30</td>
      <td id="T_d7b5a_row11_col3" class="data row11 col3" >3</td>
      <td id="T_d7b5a_row11_col4" class="data row11 col4" >0.275065</td>
      <td id="T_d7b5a_row11_col5" class="data row11 col5" >0.145496</td>
      <td id="T_d7b5a_row11_col6" class="data row11 col6" >0.522149</td>
      <td id="T_d7b5a_row11_col7" class="data row11 col7" >0.526794</td>
      <td id="T_d7b5a_row11_col8" class="data row11 col8" >-0.773485</td>
      <td id="T_d7b5a_row11_col9" class="data row11 col9" >0.188105</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row12_col0" class="data row12 col0" >Permanent Portfolio</td>
      <td id="T_d7b5a_row12_col1" class="data row12 col1" >Trend Model</td>
      <td id="T_d7b5a_row12_col2" class="data row12 col2" >2008-05-30</td>
      <td id="T_d7b5a_row12_col3" class="data row12 col3" >4</td>
      <td id="T_d7b5a_row12_col4" class="data row12 col4" >0.050840</td>
      <td id="T_d7b5a_row12_col5" class="data row12 col5" >0.050930</td>
      <td id="T_d7b5a_row12_col6" class="data row12 col6" >0.048139</td>
      <td id="T_d7b5a_row12_col7" class="data row12 col7" >1.056098</td>
      <td id="T_d7b5a_row12_col8" class="data row12 col8" >-0.069267</td>
      <td id="T_d7b5a_row12_col9" class="data row12 col9" >0.735267</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row13_col0" class="data row13 col0" >Permanent Portfolio</td>
      <td id="T_d7b5a_row13_col1" class="data row13 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row13_col2" class="data row13 col2" >2008-05-30</td>
      <td id="T_d7b5a_row13_col3" class="data row13 col3" >4</td>
      <td id="T_d7b5a_row13_col4" class="data row13 col4" >0.071370</td>
      <td id="T_d7b5a_row13_col5" class="data row13 col5" >0.069730</td>
      <td id="T_d7b5a_row13_col6" class="data row13 col6" >0.088870</td>
      <td id="T_d7b5a_row13_col7" class="data row13 col7" >0.803084</td>
      <td id="T_d7b5a_row13_col8" class="data row13 col8" >-0.171501</td>
      <td id="T_d7b5a_row13_col9" class="data row13 col9" >0.406589</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row14_col0" class="data row14 col0" >Modified Permanent Portfolio 2x</td>
      <td id="T_d7b5a_row14_col1" class="data row14 col1" >Trend Model</td>
      <td id="T_d7b5a_row14_col2" class="data row14 col2" >2005-11-30</td>
      <td id="T_d7b5a_row14_col3" class="data row14 col3" >5</td>
      <td id="T_d7b5a_row14_col4" class="data row14 col4" >0.118760</td>
      <td id="T_d7b5a_row14_col5" class="data row14 col5" >0.110223</td>
      <td id="T_d7b5a_row14_col6" class="data row14 col6" >0.168236</td>
      <td id="T_d7b5a_row14_col7" class="data row14 col7" >0.705917</td>
      <td id="T_d7b5a_row14_col8" class="data row14 col8" >-0.242233</td>
      <td id="T_d7b5a_row14_col9" class="data row14 col9" >0.455029</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row15_col0" class="data row15 col0" >Modified Permanent Portfolio 2x</td>
      <td id="T_d7b5a_row15_col1" class="data row15 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row15_col2" class="data row15 col2" >2005-11-30</td>
      <td id="T_d7b5a_row15_col3" class="data row15 col3" >5</td>
      <td id="T_d7b5a_row15_col4" class="data row15 col4" >0.083650</td>
      <td id="T_d7b5a_row15_col5" class="data row15 col5" >0.076793</td>
      <td id="T_d7b5a_row15_col6" class="data row15 col6" >0.138908</td>
      <td id="T_d7b5a_row15_col7" class="data row15 col7" >0.602202</td>
      <td id="T_d7b5a_row15_col8" class="data row15 col8" >-0.392061</td>
      <td id="T_d7b5a_row15_col9" class="data row15 col9" >0.195870</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row16_col0" class="data row16 col0" >Combined Sectors</td>
      <td id="T_d7b5a_row16_col1" class="data row16 col1" >Trend Model</td>
      <td id="T_d7b5a_row16_col2" class="data row16 col2" >1999-12-31</td>
      <td id="T_d7b5a_row16_col3" class="data row16 col3" >11</td>
      <td id="T_d7b5a_row16_col4" class="data row16 col4" >0.069447</td>
      <td id="T_d7b5a_row16_col5" class="data row16 col5" >0.067024</td>
      <td id="T_d7b5a_row16_col6" class="data row16 col6" >0.095466</td>
      <td id="T_d7b5a_row16_col7" class="data row16 col7" >0.727455</td>
      <td id="T_d7b5a_row16_col8" class="data row16 col8" >-0.138255</td>
      <td id="T_d7b5a_row16_col9" class="data row16 col9" >0.484785</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row17_col0" class="data row17 col0" >Combined Sectors</td>
      <td id="T_d7b5a_row17_col1" class="data row17 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row17_col2" class="data row17 col2" >1999-12-31</td>
      <td id="T_d7b5a_row17_col3" class="data row17 col3" >11</td>
      <td id="T_d7b5a_row17_col4" class="data row17 col4" >0.096022</td>
      <td id="T_d7b5a_row17_col5" class="data row17 col5" >0.082980</td>
      <td id="T_d7b5a_row17_col6" class="data row17 col6" >0.180283</td>
      <td id="T_d7b5a_row17_col7" class="data row17 col7" >0.532616</td>
      <td id="T_d7b5a_row17_col8" class="data row17 col8" >-0.522082</td>
      <td id="T_d7b5a_row17_col9" class="data row17 col9" >0.158941</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row18_col0" class="data row18 col0" >Combined Sectors 2x</td>
      <td id="T_d7b5a_row18_col1" class="data row18 col1" >Trend Model</td>
      <td id="T_d7b5a_row18_col2" class="data row18 col2" >1999-12-31</td>
      <td id="T_d7b5a_row18_col3" class="data row18 col3" >11</td>
      <td id="T_d7b5a_row18_col4" class="data row18 col4" >0.114121</td>
      <td id="T_d7b5a_row18_col5" class="data row18 col5" >0.100323</td>
      <td id="T_d7b5a_row18_col6" class="data row18 col6" >0.191963</td>
      <td id="T_d7b5a_row18_col7" class="data row18 col7" >0.594495</td>
      <td id="T_d7b5a_row18_col8" class="data row18 col8" >-0.335119</td>
      <td id="T_d7b5a_row18_col9" class="data row18 col9" >0.299365</td>
    </tr>
    <tr>
      <td id="T_d7b5a_row19_col0" class="data row19 col0" >Combined Sectors 2x</td>
      <td id="T_d7b5a_row19_col1" class="data row19 col1" >Equal Weight Buy & Hold</td>
      <td id="T_d7b5a_row19_col2" class="data row19 col2" >1999-12-31</td>
      <td id="T_d7b5a_row19_col3" class="data row19 col3" >11</td>
      <td id="T_d7b5a_row19_col4" class="data row19 col4" >0.096022</td>
      <td id="T_d7b5a_row19_col5" class="data row19 col5" >0.082980</td>
      <td id="T_d7b5a_row19_col6" class="data row19 col6" >0.180283</td>
      <td id="T_d7b5a_row19_col7" class="data row19 col7" >0.532616</td>
      <td id="T_d7b5a_row19_col8" class="data row19 col8" >-0.522082</td>
      <td id="T_d7b5a_row19_col9" class="data row19 col9" >0.158941</td>
    </tr>
  </tbody>
</table>




```python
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
```


Table 29: The Trend Model's Contribution By Portfolio



<style type="text/css">
</style>
<table id="T_2f77c">
  <thead>
    <tr>
      <th id="T_2f77c_level0_col0" class="col_heading level0 col0" >Portfolio</th>
      <th id="T_2f77c_level0_col1" class="col_heading level0 col1" >Mean Invested</th>
      <th id="T_2f77c_level0_col2" class="col_heading level0 col2" >CAGR Change</th>
      <th id="T_2f77c_level0_col3" class="col_heading level0 col3" >Volatility Change</th>
      <th id="T_2f77c_level0_col4" class="col_heading level0 col4" >Sharpe Change</th>
      <th id="T_2f77c_level0_col5" class="col_heading level0 col5" >Drawdown Change</th>
      <th id="T_2f77c_level0_col6" class="col_heading level0 col6" >MAR Change</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td id="T_2f77c_row0_col0" class="data row0 col0" >Diversified</td>
      <td id="T_2f77c_row0_col1" class="data row0 col1" >0.640793</td>
      <td id="T_2f77c_row0_col2" class="data row0 col2" >-0.004942</td>
      <td id="T_2f77c_row0_col3" class="data row0 col3" >-0.043219</td>
      <td id="T_2f77c_row0_col4" class="data row0 col4" >0.267565</td>
      <td id="T_2f77c_row0_col5" class="data row0 col5" >0.254348</td>
      <td id="T_2f77c_row0_col6" class="data row0 col6" >0.478010</td>
    </tr>
    <tr>
      <td id="T_2f77c_row1_col0" class="data row1 col0" >S&P 500</td>
      <td id="T_2f77c_row1_col1" class="data row1 col1" >0.744395</td>
      <td id="T_2f77c_row1_col2" class="data row1 col2" >-0.013379</td>
      <td id="T_2f77c_row1_col3" class="data row1 col3" >-0.068903</td>
      <td id="T_2f77c_row1_col4" class="data row1 col4" >0.172885</td>
      <td id="T_2f77c_row1_col5" class="data row1 col5" >0.350878</td>
      <td id="T_2f77c_row1_col6" class="data row1 col6" >0.266757</td>
    </tr>
    <tr>
      <td id="T_2f77c_row2_col0" class="data row2 col0" >All Stock</td>
      <td id="T_2f77c_row2_col1" class="data row2 col1" >0.695436</td>
      <td id="T_2f77c_row2_col2" class="data row2 col2" >-0.004209</td>
      <td id="T_2f77c_row2_col3" class="data row2 col3" >-0.099748</td>
      <td id="T_2f77c_row2_col4" class="data row2 col4" >0.225779</td>
      <td id="T_2f77c_row2_col5" class="data row2 col5" >0.429721</td>
      <td id="T_2f77c_row2_col6" class="data row2 col6" >0.331152</td>
    </tr>
    <tr>
      <td id="T_2f77c_row3_col0" class="data row3 col0" >All Stock 2x</td>
      <td id="T_2f77c_row3_col1" class="data row3 col1" >1.386507</td>
      <td id="T_2f77c_row3_col2" class="data row3 col2" >0.041040</td>
      <td id="T_2f77c_row3_col3" class="data row3 col3" >0.023061</td>
      <td id="T_2f77c_row3_col4" class="data row3 col4" >0.129446</td>
      <td id="T_2f77c_row3_col5" class="data row3 col5" >0.276481</td>
      <td id="T_2f77c_row3_col6" class="data row3 col6" >0.247283</td>
    </tr>
    <tr>
      <td id="T_2f77c_row4_col0" class="data row4 col0" >Leveraged Stock 2x</td>
      <td id="T_2f77c_row4_col1" class="data row4 col1" >0.647100</td>
      <td id="T_2f77c_row4_col2" class="data row4 col2" >-0.083714</td>
      <td id="T_2f77c_row4_col3" class="data row4 col3" >-0.147374</td>
      <td id="T_2f77c_row4_col4" class="data row4 col4" >-0.113298</td>
      <td id="T_2f77c_row4_col5" class="data row4 col5" >0.306013</td>
      <td id="T_2f77c_row4_col6" class="data row4 col6" >0.013966</td>
    </tr>
    <tr>
      <td id="T_2f77c_row5_col0" class="data row5 col0" >Leveraged Stock 3x</td>
      <td id="T_2f77c_row5_col1" class="data row5 col1" >0.598617</td>
      <td id="T_2f77c_row5_col2" class="data row5 col2" >-0.055237</td>
      <td id="T_2f77c_row5_col3" class="data row5 col3" >-0.241498</td>
      <td id="T_2f77c_row5_col4" class="data row5 col4" >-0.077382</td>
      <td id="T_2f77c_row5_col5" class="data row5 col5" >0.346771</td>
      <td id="T_2f77c_row5_col6" class="data row5 col6" >0.023417</td>
    </tr>
    <tr>
      <td id="T_2f77c_row6_col0" class="data row6 col0" >Permanent Portfolio</td>
      <td id="T_2f77c_row6_col1" class="data row6 col1" >0.680484</td>
      <td id="T_2f77c_row6_col2" class="data row6 col2" >-0.018801</td>
      <td id="T_2f77c_row6_col3" class="data row6 col3" >-0.040731</td>
      <td id="T_2f77c_row6_col4" class="data row6 col4" >0.253014</td>
      <td id="T_2f77c_row6_col5" class="data row6 col5" >0.102234</td>
      <td id="T_2f77c_row6_col6" class="data row6 col6" >0.328678</td>
    </tr>
    <tr>
      <td id="T_2f77c_row7_col0" class="data row7 col0" >Modified Permanent Portfolio 2x</td>
      <td id="T_2f77c_row7_col1" class="data row7 col1" >1.366084</td>
      <td id="T_2f77c_row7_col2" class="data row7 col2" >0.033430</td>
      <td id="T_2f77c_row7_col3" class="data row7 col3" >0.029328</td>
      <td id="T_2f77c_row7_col4" class="data row7 col4" >0.103715</td>
      <td id="T_2f77c_row7_col5" class="data row7 col5" >0.149828</td>
      <td id="T_2f77c_row7_col6" class="data row7 col6" >0.259159</td>
    </tr>
    <tr>
      <td id="T_2f77c_row8_col0" class="data row8 col0" >Combined Sectors</td>
      <td id="T_2f77c_row8_col1" class="data row8 col1" >0.686708</td>
      <td id="T_2f77c_row8_col2" class="data row8 col2" >-0.015956</td>
      <td id="T_2f77c_row8_col3" class="data row8 col3" >-0.084817</td>
      <td id="T_2f77c_row8_col4" class="data row8 col4" >0.194840</td>
      <td id="T_2f77c_row8_col5" class="data row8 col5" >0.383827</td>
      <td id="T_2f77c_row8_col6" class="data row8 col6" >0.325844</td>
    </tr>
    <tr>
      <td id="T_2f77c_row9_col0" class="data row9 col0" >Combined Sectors 2x</td>
      <td id="T_2f77c_row9_col1" class="data row9 col1" >1.370434</td>
      <td id="T_2f77c_row9_col2" class="data row9 col2" >0.017343</td>
      <td id="T_2f77c_row9_col3" class="data row9 col3" >0.011680</td>
      <td id="T_2f77c_row9_col4" class="data row9 col4" >0.061879</td>
      <td id="T_2f77c_row9_col5" class="data row9 col5" >0.186963</td>
      <td id="T_2f77c_row9_col6" class="data row9 col6" >0.140424</td>
    </tr>
  </tbody>
</table>



There are only a few cases where the trend model outperforms its benchmark on a total return basis - the combined sectors 2x portfolio, the modified permanent 2x portfolio, and the all stock 2x portfolio. Note specifically that in every case, the volatility is slightly higher, but the Sharpe ratio is higher, the drawdown is lower, and the MAR ratio is higher as well.

### Narrowing The Field

With the above comparison, we'll now narrow the field down to the following:

* S&P 500
* All Stock 2x
* Modified Permanent Portfolio 2x
* Combined Sectors 2x

For this final comparison, we'll use the buy and hold S&P 500 as the benchmark.


```python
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
```


Table 30: All Portfolios Side By Side, Trend Model vs Buy & Hold



<style type="text/css">
</style>
<table id="T_85023">
  <thead>
    <tr>
      <th id="T_85023_level0_col0" class="col_heading level0 col0" >Portfolio</th>
      <th id="T_85023_level0_col1" class="col_heading level0 col1" >Series</th>
      <th id="T_85023_level0_col2" class="col_heading level0 col2" >Start</th>
      <th id="T_85023_level0_col3" class="col_heading level0 col3" >Funds</th>
      <th id="T_85023_level0_col4" class="col_heading level0 col4" >Mean Return</th>
      <th id="T_85023_level0_col5" class="col_heading level0 col5" >CAGR</th>
      <th id="T_85023_level0_col6" class="col_heading level0 col6" >Volatility</th>
      <th id="T_85023_level0_col7" class="col_heading level0 col7" >Sharpe</th>
      <th id="T_85023_level0_col8" class="col_heading level0 col8" >Max Drawdown</th>
      <th id="T_85023_level0_col9" class="col_heading level0 col9" >MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td id="T_85023_row0_col0" class="data row0 col0" >S&P 500</td>
      <td id="T_85023_row0_col1" class="data row0 col1" >Trend Model</td>
      <td id="T_85023_row0_col2" class="data row0 col2" >1994-01-31</td>
      <td id="T_85023_row0_col3" class="data row0 col3" >1</td>
      <td id="T_85023_row0_col4" class="data row0 col4" >0.095106</td>
      <td id="T_85023_row0_col5" class="data row0 col5" >0.092008</td>
      <td id="T_85023_row0_col6" class="data row0 col6" >0.118772</td>
      <td id="T_85023_row0_col7" class="data row0 col7" >0.800749</td>
      <td id="T_85023_row0_col8" class="data row0 col8" >-0.201017</td>
      <td id="T_85023_row0_col9" class="data row0 col9" >0.457712</td>
    </tr>
    <tr>
      <td id="T_85023_row1_col0" class="data row1 col0" >S&P 500</td>
      <td id="T_85023_row1_col1" class="data row1 col1" >Equal Weight Buy & Hold</td>
      <td id="T_85023_row1_col2" class="data row1 col2" >1994-01-31</td>
      <td id="T_85023_row1_col3" class="data row1 col3" >1</td>
      <td id="T_85023_row1_col4" class="data row1 col4" >0.117834</td>
      <td id="T_85023_row1_col5" class="data row1 col5" >0.105387</td>
      <td id="T_85023_row1_col6" class="data row1 col6" >0.187675</td>
      <td id="T_85023_row1_col7" class="data row1 col7" >0.627864</td>
      <td id="T_85023_row1_col8" class="data row1 col8" >-0.551894</td>
      <td id="T_85023_row1_col9" class="data row1 col9" >0.190955</td>
    </tr>
    <tr>
      <td id="T_85023_row2_col0" class="data row2 col0" >All Stock 2x</td>
      <td id="T_85023_row2_col1" class="data row2 col1" >Trend Model</td>
      <td id="T_85023_row2_col2" class="data row2 col2" >2004-04-30</td>
      <td id="T_85023_row2_col3" class="data row2 col3" >3</td>
      <td id="T_85023_row2_col4" class="data row2 col4" >0.148434</td>
      <td id="T_85023_row2_col5" class="data row2 col5" >0.126125</td>
      <td id="T_85023_row2_col6" class="data row2 col6" >0.243077</td>
      <td id="T_85023_row2_col7" class="data row2 col7" >0.610645</td>
      <td id="T_85023_row2_col8" class="data row2 col8" >-0.324307</td>
      <td id="T_85023_row2_col9" class="data row2 col9" >0.388905</td>
    </tr>
    <tr>
      <td id="T_85023_row3_col0" class="data row3 col0" >Modified Permanent Portfolio 2x</td>
      <td id="T_85023_row3_col1" class="data row3 col1" >Trend Model</td>
      <td id="T_85023_row3_col2" class="data row3 col2" >2005-11-30</td>
      <td id="T_85023_row3_col3" class="data row3 col3" >5</td>
      <td id="T_85023_row3_col4" class="data row3 col4" >0.118760</td>
      <td id="T_85023_row3_col5" class="data row3 col5" >0.110223</td>
      <td id="T_85023_row3_col6" class="data row3 col6" >0.168236</td>
      <td id="T_85023_row3_col7" class="data row3 col7" >0.705917</td>
      <td id="T_85023_row3_col8" class="data row3 col8" >-0.242233</td>
      <td id="T_85023_row3_col9" class="data row3 col9" >0.455029</td>
    </tr>
    <tr>
      <td id="T_85023_row4_col0" class="data row4 col0" >Combined Sectors 2x</td>
      <td id="T_85023_row4_col1" class="data row4 col1" >Trend Model</td>
      <td id="T_85023_row4_col2" class="data row4 col2" >1999-12-31</td>
      <td id="T_85023_row4_col3" class="data row4 col3" >11</td>
      <td id="T_85023_row4_col4" class="data row4 col4" >0.114121</td>
      <td id="T_85023_row4_col5" class="data row4 col5" >0.100323</td>
      <td id="T_85023_row4_col6" class="data row4 col6" >0.191963</td>
      <td id="T_85023_row4_col7" class="data row4 col7" >0.594495</td>
      <td id="T_85023_row4_col8" class="data row4 col8" >-0.335119</td>
      <td id="T_85023_row4_col9" class="data row4 col9" >0.299365</td>
    </tr>
  </tbody>
</table>




```python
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
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_152_0.png)
    



```python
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
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_153_0.png)
    


But this isn't a true comparison given the date ranges. So let's normalize the portfolio values to start at the same point.


```python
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
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_155_0.png)
    



```python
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
```


    
![png](multi-asset-trend-following-part-2_files/multi-asset-trend-following-part-2_156_0.png)
    


These plots tell a completely different story. Granted, we have a date range limited to beginning in 2000/2004/2005 (depending on portfolio), but over the past 26 years, one would have been better off with 3 out of the 4 trend portfolio options. And an argument could be made that holding the S&P 500 trend portfolio would have been a better overall experience for an investor.

## Conclusion

Using our model from part 1 and increasing the number of portfolio combinations produced a very interesting set of results.

1. **The trend overlay nearly always costs return for unlevered portfolios and that sacrific is not worth it.**

We see this illustrated in the isolated comparison of what the trend overlay does to each portfolio's summary statistics.

2. **The trend overlay significantly reduces volatility and increases Sharpe ratios.**

We also see this illustrated in the comparion. The old exceptions to this pattern are the leveraged 2x and 3x ETF portfolios. Those lose return, and reduce volatility, but not enough to actually increase the Sharpe ratio. This is a result of the variance drag that we saw and discussed in those sections.

3. **The trend overlay dramatically reduces drawdowns.**

It is categorically true that the trend overlay dramatically reduces drawdowns across all portfolios it is applied to. This is not a surprise, but is the expected behavior given the design of the model.

4. **MAR ratios improve across all portfolios with the trend overlay applied.**

The MAR ratio, which measures compound return to maximum drawdown, increase across all trend portfolios. The increases are minimal for the leveraged 2x and 3x ETF portfolios, but for the remainder this increase is significant.

5. **Diversification helps, but is not the primary driver.**

We can see that diversification across asset classes and geography provides benefits. The global all stock 2x portfolio sees a benefit in 2012-2013 when emerging markets performed well and the S&P was flat. The modified permanent portfolio 2x see this a benefit in 2024 and 2025 from holding gold.

6. **The model responds slower to rallies and declines.**

When the market rallies or declines, the model does not immediately adjust to the new trend. It takes time for the moving averages to reflect the change in market direction, causing a lag in the model's response. This can help during whipsaw periods by avoiding premature trades that would otherwise occur if the model reacted instantly to short-term fluctuations, but it also means the model may miss out on the initial part of sustained trends.

7. **The financing costs are real, but are worth it.**

The leveraged portfolios do pay substantial financing costs, but these costs are more than offset by the additional returns generated through leverage, making the overall strategy worthwhile for investors who can manage the associated risks.

8. **Investors have a choice.**

At the end of the day, we produce truly three viable portfolios, which investors can choose from based on their preferences.

- For a global stock portfolio, choose the "all stock 2x" portfolio.
- For a globally diversified, all-weather, risk-managed approach, choose the "modified permanent portfolio 2x" portfolio.
- For a concentrated U.S. equity portfolio, choose the "combined sectors 2x" portfolio.

## Future Investigation

Some areas for future investigation include:

- Adding a monthly contribution to the portfolios and analyzing its impact on long-term performance.
- Modifying the benchmarks to include monthly or annual rebalancing.
- Extending the datasets to include more historical data for a longer-term analysis.

## References

None


