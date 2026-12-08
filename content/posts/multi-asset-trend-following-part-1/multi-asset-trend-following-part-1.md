## Introduction

In this post, we will build a multi-asset trend following model using ETFs, where the size of each position is set by the strength and direction of a price based moving average signal. This is based on our work on the [predictive power of moving averages](https://www.jaredszajkowski.com/posts/predictive-power-moving-averages/).

The idea behind trend following is simple: hold an asset while the price is rising, and not while the price is falling. The implementation is where it gets tricky, with selection of lookback periods, position sizing, and rebalancing frequency all playing a part in the strategy.

A single moving average forces a binary choice - to hold or not hold a position - which often can result in whipsawing. What we will attempt to do instead is use an array of moving averages, each with a different lookback, and blend their signals to develop a "trend strength indicator", which measures the degree to which an asset is in an overall trend. Furthermore, we will use several different asset classes in conjunction, and allocate capital across them based on their individual trend strengths. The result is a portfolio that scales its exposure smoothly, across both asset classes and allocations.

## Python Imports


```python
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
* [fred_pull_treasuries](/posts/reusable-extensible-python-functions-financial-data-analysis/#fred_pull_treasuries): Download daily Treasury constant maturity yields from FRED, combine them into a single DataFrame, and export it.
* [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
* [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
* [plot_time_series](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_time_series): Plot the time series data from a DataFrame for a specified date range and columns.
* [summary_stats](/posts/reusable-extensible-python-functions-financial-data-analysis/#summary_stats): Generate summary statistics for a series of returns.
* [trend_following_strategy](/posts/reusable-extensible-python-functions-financial-data-analysis/#trend_following_strategy): A class that runs the full multi-asset trend following pipeline, from data to charts, using the functions above.
* [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.

The `TrendFollowingStrategy` class takes every parameter of the model in its constructor and calls the other functions in order: pull and combine the data, build the month end frame, generate signals, backtest, and build buy and hold benchmarks. We walk through each of those steps below.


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

## The Model

### Signal Construction

For each fund $i$ we calculate a set of $M$ moving averages of the adjusted close, one for each lookback duration in our array. The averages are computed on month end closes, so a lookback of 10 means the average of the last ten month end prices. The averages can be exponential or simple, set by the `ma_type` argument; we use simple here, since it provides a uniform response to each lookback, rather than reacting faster recent changes in price. For each fund, the signal collects the binary votes for each lookback, counting a 1 if the price is above it, or zero if below. The fraction of votes in favor is the fund's signal strength, a number between zero and one, which we refer to as the "trend strength indicator":

$$ s_{i,t} = \frac{1}{M} \sum_{j=1}^{M} \mathbb{1}\left[ P_{i,t} > \text{SMA}_{j}\left(P_{i}\right)_{t} \right] $$

Signal strength is then divided by $N_t$, the number of funds with price data available at time $t$, to give the target portfolio weight:

$$ w_{i,t} = \frac{s_{i,t}}{N_t} $$

This normalization means a single fund can never take more than $1/N_t$ of the portfolio, and the weights across all funds sum to at most one. The balance of the portfolio that the model does not allocate is held as cash.

### Signal Timing

Because the averages are built from month end closes, the natural schedule is to evaluate the signal at a month end close and trade on it at that same close:

$$ w^{\text{applied}}_{i,t} = w_{i,t} $$

This is the convention in monthly tactical allocation work, and it is set here by passing `signal_lag=0` to `create_ma_trend_signals`.

Technically, it is not possible to transact at a closing price that has not yet been observed, so the evaluation schedule grants the model slight look-ahead bias; in practice one would either compute the signal after the close and trade at the next open or close, or execute it within 10-15 minutes of the close of trading, and implement trade at close or trade at settlement orders. For our purposes, unless there are significant moves in the prices of the underlying assets during the last 10 minutes of trading, it will not materially change the outcome of the model.

The backtest below still uses daily marking for the portfolio, which means this is the only timing compromise in the model. Everything downstream of the signal, including returns, drawdowns, and financing, is computed on real daily prices and holdings.

### Rebalancing

Rebalancing the portfolio on a daily basis would generate an enormous amount of turnover. This turnover would likely lead to significant trading costs, and for our goal of capturing changes in medium-term to long-term trends, we are better served by rebalancing on a monthly basis. This also matches the frequency of the signal itself. Since the averages only update on month end closes, the target weights only change once a month, and trading more often than that would merely be correcting price drift toward an unchanged target.

## Model Parameters

We need to specify a series of model parameters for the strategy, including the funds and their weights, the lookback periods for the moving averages, the type of moving average to use (simple or exponential), the rate earned on the cash balance, and the settings for the portfolio backtest. All of these are passed to `TrendFollowingStrategy` when it is created, so we set them all up front.

### Fund List & Weights

The ten funds below span *most* of the major liquid asset classes. Three are equity index exposures (US, developed, and emerging markets), two are Treasury exposures (7-10 year and 20+ year), two are corporate bond exposures (investment grade and high yield), one is real estate, one is gold, and the last is a general commodities fund.

The fund weights are all set to 1, indicating an equal allocation to each fund. This simplifies the initial analysis and ensures that no single fund dominates the portfolio due to a larger weight. However, this gives the flexibility to allocate a higher percentage of the portfolio capital to certain asset classes if desired. For example, instead of equities receiving 30% of the available capital (3 out of 10 ETFs), we could assign higher weights to equities and lower weights to bonds or other asset classes to reflect a more aggressive equity allocation.


```python
# List of funds to be used
fund_list = sorted(
    [
        "IVV",  # iShares Core S&P 500 ETF
        "EFA",  # iShares MSCI EAFE ETF
        "EEM",  # iShares MSCI Emerging Markets ETF
        "IEF",  # iShares 7-10 Year Treasury Bond ETF
        "TLT",  # iShares 20+ Year Treasury Bond ETF
        "LQD",  # iShares iBoxx $ Investment Grade Corporate Bond ETF
        "HYG",  # iShares iBoxx $ High Yield Corporate Bond ETF
        "IAU",  # iShares Gold Trust
        "IYR",  # iShares U.S. Real Estate ETF
        "GSG",  # iShares S&P GSCI Commodity-Indexed Trust
    ]
)

# Fund weights corresponding to each fund in `fund_list`; default is 1.0
fund_weights = [1.0] * len(fund_list)

print(f"Number of funds: {len(fund_list)}")
print(f"Fund list: {fund_list}")
print(f"Fund weights: {fund_weights}")
```

    Number of funds: 10
    Fund list: ['EEM', 'EFA', 'GSG', 'HYG', 'IAU', 'IEF', 'IVV', 'IYR', 'LQD', 'TLT']
    Fund weights: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]


### Moving Averages


```python
# Type of moving average, either "EMA" or "SMA"
ma_type = "SMA"

# List of moving average intervals, in months
ma_list = list(range(3, 13))

print(f"Moving average type: {ma_type}")
print(f"Number of intervals: {len(ma_list)}")
print(f"Lookback intervals (months): {ma_list}")
```

    Moving average type: SMA
    Number of intervals: 10
    Lookback intervals (months): [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]


Here we have 10 lookback periods, ranging from 3 to 12 months in increments of one month. These are true calendar months measured on month end closes. We could use trading-day proxies instead, but that would introduce slight inaccuracies compared to the actual calendar month returns, and would move our rebalance dates away from the true month ends. We are attempting to avoid "rebalancing timing luck" or selection bias here, and using true calendar months helps achieve that goal.

### Cash Rate

We suspect that the model will allocate to cash (however unknown exactly what portion of the portfolio and how long), so it's worth it to specify the rate that cash earns. We use the 3 month Treasury constant maturity yield from FRED, which is a fair proxy for what an uninvested balance could actually have earned. We could do this with a 1-3 month Treasury ETF as well, such as SGOV, but the FRED series gives us a longer and more complete history to work with.


```python
# Pull the 3 month Treasury bill rate from FRED, already converted to decimal.
# Exports stay off so a single series doesn't overwrite the full yield curve file.
cash_rate = fred_pull_treasuries(
    base_directory=DATA_DIR,
    series={"DGS3MO": "3M"},
    source="FRED",
    asset_class="Treasuries",
    excel_export=False,
    pickle_export=False,
    output_confirmation=False,
)["3M"]

print(
    f"Cash rate range: {cash_rate.index.min().date()} to {cash_rate.index.max().date()}"
)

display(Markdown(f"Table {next(table_number)}: 3 Month Treasury Bill Yield"))
display(cash_rate)
```

    Cash rate range: 1981-09-01 to 2026-12-07



Table 1: 3 Month Treasury Bill Yield



    Date
    1981-09-01   0.170
    1981-09-02   0.166
    1981-09-03   0.170
    1981-09-04   0.166
    1981-09-08   0.165
                  ... 
    2026-12-01   0.043
    2026-12-02   0.043
    2026-12-03   0.043
    2026-12-04   0.043
    2026-12-07   0.044
    Name: 3M, Length: 11315, dtype: float64


### Strategy Parameters

Similar to the model parameters above, we need to set some baseline parameters for the portfolio backtest.

We start with $10,000, make no further contributions, rebalance at the last trading day of each month, charge 10 basis points on traded notional to approximate the round trip cost of spread and commission, and assume no leverage.


```python
starting_cash = 10000
cash_contrib = 0
rebal_interval = "ME"
trans_cost_pct = 0.001

# Financing. Leverage of 1.0 means the portfolio can never borrow; the
# borrow spread is what a broker charges over the benchmark rate on margin.
leverage = 1.0
borrow_spread = 0.015
```

### Create The Strategy

With every parameter set, we create the strategy. Nothing is calculated yet; each of the sections below runs one step of the pipeline and looks at what it produced.


```python
strategy = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=ma_type,
    ma_list=ma_list,
    cash_rate=cash_rate,
    starting_cash=starting_cash,
    cash_contrib=cash_contrib,
    rebal_interval=rebal_interval,
    trans_cost_pct=trans_cost_pct,
    leverage=leverage,
    borrow_spread=borrow_spread,
    label="Diversified",
    data_dir=DATA_DIR,
    pull_data=True,
    export=True,
)

# Name used to prefix every file this post exports, so that runs with
# different fund lists never overwrite each other's output
plan_name = strategy.plan_name

print(strategy)
print(f"Plan name: {plan_name}")
```

    TrendFollowingStrategy('Diversified', funds=['EEM', 'EFA', 'GSG', 'HYG', 'IAU', 'IEF', 'IVV', 'IYR', 'LQD', 'TLT'], SMA [3, 4, 5, 6, 7, 8, 9, 10, 11, 12], leverage=1.0, not run)
    Plan name: EEM_EFA_GSG_HYG_IAU_IEF_IVV_IYR_LQD_TLT


## Data

### Acquire And Combine Fund Data

We pull daily price data for each fund from Yahoo Finance with `adjusted=False`, which returns both the unadjusted close and the adjusted close. This step can be skipped if the data has already been cached, by creating the strategy with `pull_data=False`.

We then load each fund, rename its columns to carry the ticker symbol, keep the close and adjusted close, and concatenate everything into a single date-indexed DataFrame. Note that we are using the adjusted close (incorporating both splits and dividends) for all calculations.


```python
pandas_set_decimal_places(2)

fund_data = strategy.load_data()

display(Markdown(f"Table {next(table_number)}: Daily Fund Price Data"))
display(fund_data)
```


Table 2: Daily Fund Price Data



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
      <th>EEM_Adj_Close</th>
      <th>EEM_Close</th>
      <th>EFA_Adj_Close</th>
      <th>EFA_Close</th>
      <th>GSG_Adj_Close</th>
      <th>GSG_Close</th>
      <th>HYG_Adj_Close</th>
      <th>HYG_Close</th>
      <th>IAU_Adj_Close</th>
      <th>IAU_Close</th>
      <th>IEF_Adj_Close</th>
      <th>IEF_Close</th>
      <th>IVV_Adj_Close</th>
      <th>IVV_Close</th>
      <th>IYR_Adj_Close</th>
      <th>IYR_Close</th>
      <th>LQD_Adj_Close</th>
      <th>LQD_Close</th>
      <th>TLT_Adj_Close</th>
      <th>TLT_Close</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2000-05-19</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>88.08</td>
      <td>140.69</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>2000-05-22</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>87.53</td>
      <td>139.81</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>2000-05-23</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>86.20</td>
      <td>137.69</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>2000-05-24</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>87.49</td>
      <td>139.75</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>2000-05-25</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>86.69</td>
      <td>138.47</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>...</th>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
    </tr>
    <tr>
      <th>2026-12-01</th>
      <td>60.42</td>
      <td>60.42</td>
      <td>101.00</td>
      <td>101.00</td>
      <td>33.26</td>
      <td>33.26</td>
      <td>76.24</td>
      <td>76.24</td>
      <td>67.80</td>
      <td>67.80</td>
      <td>90.52</td>
      <td>90.52</td>
      <td>742.32</td>
      <td>742.32</td>
      <td>100.65</td>
      <td>100.65</td>
      <td>102.85</td>
      <td>102.85</td>
      <td>79.88</td>
      <td>79.88</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>59.96</td>
      <td>59.96</td>
      <td>101.86</td>
      <td>101.86</td>
      <td>33.45</td>
      <td>33.45</td>
      <td>76.33</td>
      <td>76.33</td>
      <td>68.80</td>
      <td>68.80</td>
      <td>90.41</td>
      <td>90.41</td>
      <td>742.19</td>
      <td>742.19</td>
      <td>101.13</td>
      <td>101.13</td>
      <td>102.91</td>
      <td>102.91</td>
      <td>79.80</td>
      <td>79.80</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>60.55</td>
      <td>60.55</td>
      <td>102.01</td>
      <td>102.01</td>
      <td>32.90</td>
      <td>32.90</td>
      <td>76.33</td>
      <td>76.33</td>
      <td>70.28</td>
      <td>70.28</td>
      <td>90.39</td>
      <td>90.39</td>
      <td>742.50</td>
      <td>742.50</td>
      <td>101.41</td>
      <td>101.41</td>
      <td>102.97</td>
      <td>102.97</td>
      <td>79.87</td>
      <td>79.87</td>
    </tr>
    <tr>
      <th>2026-12-04</th>
      <td>59.13</td>
      <td>59.13</td>
      <td>101.56</td>
      <td>101.56</td>
      <td>32.56</td>
      <td>32.56</td>
      <td>76.35</td>
      <td>76.35</td>
      <td>71.13</td>
      <td>71.13</td>
      <td>90.88</td>
      <td>90.88</td>
      <td>731.42</td>
      <td>731.42</td>
      <td>102.42</td>
      <td>102.42</td>
      <td>103.24</td>
      <td>103.24</td>
      <td>80.51</td>
      <td>80.51</td>
    </tr>
    <tr>
      <th>2026-12-07</th>
      <td>58.03</td>
      <td>58.03</td>
      <td>101.52</td>
      <td>101.52</td>
      <td>32.01</td>
      <td>32.01</td>
      <td>76.16</td>
      <td>76.16</td>
      <td>71.05</td>
      <td>71.05</td>
      <td>90.97</td>
      <td>90.97</td>
      <td>724.36</td>
      <td>724.36</td>
      <td>101.94</td>
      <td>101.94</td>
      <td>103.21</td>
      <td>103.21</td>
      <td>80.63</td>
      <td>80.63</td>
    </tr>
  </tbody>
</table>
<p>6677 rows × 20 columns</p>
</div>


### Month End Price Data

The moving averages in this model are defined in calendar months, so we need a second frame holding one row per month. We take the last available observation in each month and stamp it at that actual trading day rather than at the calendar month end, since the last day of a month is frequently a weekend or a holiday. Keeping the real trading date means the month end signal lands on exactly the row where the month end rebalance occurs.

We also drop the final month when it has not finished yet. Without that, the most recent row would be a partial month.


```python
month_end_data = strategy.month_end_data

# The trailing month is dropped if it is still in progress, judged against the
# last business day of that month
last_date = fund_data.index[-1]
if month_end_data.index[-1] < last_date:
    print(f"Dropped incomplete trailing month ending {last_date.date()}")

print(f"Daily rows: {len(fund_data)}, month end rows: {len(month_end_data)}")
print(
    f"Month end range: {month_end_data.index.min().date()} to {month_end_data.index.max().date()}"
)
```

    Dropped incomplete trailing month ending 2026-12-07
    Daily rows: 6677, month end rows: 319
    Month end range: 2000-05-31 to 2026-11-30


### Inception Dates

The fund inception dates vary, so the usable history of the portfolio is capped by whichever fund launched last (most recently).


```python
inception = strategy.inception

display(
    Markdown(f"Table {next(table_number)}: Fund Inception Dates And Observation Counts")
)
display(inception)
```


Table 3: Fund Inception Dates And Observation Counts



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
      <td>5951</td>
    </tr>
    <tr>
      <th>EFA</th>
      <td>2001-08-27</td>
      <td>6357</td>
    </tr>
    <tr>
      <th>GSG</th>
      <td>2006-07-21</td>
      <td>5127</td>
    </tr>
    <tr>
      <th>HYG</th>
      <td>2007-04-11</td>
      <td>4947</td>
    </tr>
    <tr>
      <th>IAU</th>
      <td>2005-01-28</td>
      <td>5499</td>
    </tr>
    <tr>
      <th>IEF</th>
      <td>2002-07-30</td>
      <td>6129</td>
    </tr>
    <tr>
      <th>IVV</th>
      <td>2000-05-19</td>
      <td>6677</td>
    </tr>
    <tr>
      <th>IYR</th>
      <td>2000-06-19</td>
      <td>6657</td>
    </tr>
    <tr>
      <th>LQD</th>
      <td>2002-07-30</td>
      <td>6129</td>
    </tr>
    <tr>
      <th>TLT</th>
      <td>2002-07-30</td>
      <td>6129</td>
    </tr>
  </tbody>
</table>
</div>


In this case, HYG was the last to launch, with an inception date of 4/11/2007.

### Backtest Start Date

The longest moving average needs one full span of months to warm up past the last inception date before the model can trade.


```python
# The last fund to launch caps the usable history
last_inception = inception["Inception"].max()

# Allow the longest moving average one full span of months to warm up past that
# date. A simple moving average reports nothing until its window is full, so the
# signal function already refuses to vote before then; this start date simply
# trims the rows where it would have returned a zero weight for that reason.
start_date = strategy.start_date_for(ma_list)

print(f"Last fund inception: {last_inception.date()}")
print(f"Backtest start date: {start_date}")
```

    Last fund inception: 2007-04-11
    Backtest start date: 2008-04-30


Based on the dates above, here is the cash rate over the same window the backtest will run.


```python
plot_time_series(
    df=cash_rate[start_date:].to_frame("3 Month Treasury Bill"),
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: 3 Month Treasury Bill Yield",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Yield",
    y_format="Percentage",
    y_format_decimal_places=1,
    y_tick_spacing=0.01,
    y_tick_rotation=0,
    y_min=0,
    caption=f"Data Source: FRED, Analysis by the Author",
)
```


    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_47_0.png)
    


## Signal Generation

### Generate Signals

The array runs from 3 to 12 months in steps of one month. Signals are generated on the month end frame across the full price history, not just the backtest window, so that the averages entering the first row of the backtest are already warmed up.

The result is then forward filled back onto the daily calendar. The portfolio therefore carries a target weight on every trading day, but that weight only changes once a month, when a new month end close updates the averages. Marking the positions daily while updating the signal monthly is what keeps the drawdown and volatility figures measured daily. A drawdown computed from month end rows alone cannot see an intra-month trough, and could understate the worst loss by several percentage points.


```python
signals, signals_daily = strategy.generate_signals()

display(Markdown(f"Table {next(table_number)}: Month End Trend Signals"))
display(signals)
```


Table 4: Month End Trend Signals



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
      <th>EEM_Adj_Close</th>
      <th>EEM_Close</th>
      <th>EFA_Adj_Close</th>
      <th>EFA_Close</th>
      <th>GSG_Adj_Close</th>
      <th>GSG_Close</th>
      <th>HYG_Adj_Close</th>
      <th>HYG_Close</th>
      <th>IAU_Adj_Close</th>
      <th>IAU_Close</th>
      <th>...</th>
      <th>TLT_SMA_7</th>
      <th>TLT_SMA_8</th>
      <th>TLT_SMA_9</th>
      <th>TLT_SMA_10</th>
      <th>TLT_SMA_11</th>
      <th>TLT_SMA_12</th>
      <th>TLT_Signal_Strength</th>
      <th>TLT_Target_Weight</th>
      <th>Total_Target_Weight</th>
      <th>Cash_Weight</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2000-05-31</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2000-06-30</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2000-07-31</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2000-08-31</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2000-09-29</th>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>...</th>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
    </tr>
    <tr>
      <th>2026-07-31</th>
      <td>64.09</td>
      <td>64.09</td>
      <td>105.58</td>
      <td>105.58</td>
      <td>32.04</td>
      <td>32.04</td>
      <td>77.91</td>
      <td>79.48</td>
      <td>76.17</td>
      <td>76.17</td>
      <td>...</td>
      <td>84.04</td>
      <td>84.02</td>
      <td>84.26</td>
      <td>84.43</td>
      <td>84.46</td>
      <td>84.24</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.55</td>
      <td>0.45</td>
    </tr>
    <tr>
      <th>2026-08-31</th>
      <td>67.02</td>
      <td>67.02</td>
      <td>107.45</td>
      <td>107.45</td>
      <td>34.03</td>
      <td>34.03</td>
      <td>78.61</td>
      <td>79.81</td>
      <td>83.71</td>
      <td>83.71</td>
      <td>...</td>
      <td>83.71</td>
      <td>83.73</td>
      <td>83.75</td>
      <td>83.99</td>
      <td>84.16</td>
      <td>84.21</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.63</td>
      <td>0.37</td>
    </tr>
    <tr>
      <th>2026-09-30</th>
      <td>66.79</td>
      <td>66.79</td>
      <td>103.89</td>
      <td>103.89</td>
      <td>35.57</td>
      <td>35.57</td>
      <td>76.47</td>
      <td>77.21</td>
      <td>78.10</td>
      <td>78.10</td>
      <td>...</td>
      <td>82.20</td>
      <td>82.89</td>
      <td>83.00</td>
      <td>83.09</td>
      <td>83.37</td>
      <td>83.58</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.35</td>
      <td>0.65</td>
    </tr>
    <tr>
      <th>2026-10-30</th>
      <td>61.04</td>
      <td>61.04</td>
      <td>103.37</td>
      <td>103.37</td>
      <td>37.02</td>
      <td>37.02</td>
      <td>77.03</td>
      <td>77.43</td>
      <td>72.92</td>
      <td>72.92</td>
      <td>...</td>
      <td>81.84</td>
      <td>82.11</td>
      <td>82.74</td>
      <td>82.85</td>
      <td>82.94</td>
      <td>83.21</td>
      <td>0.30</td>
      <td>0.03</td>
      <td>0.35</td>
      <td>0.65</td>
    </tr>
    <tr>
      <th>2026-11-30</th>
      <td>59.76</td>
      <td>59.76</td>
      <td>100.43</td>
      <td>100.43</td>
      <td>32.37</td>
      <td>32.37</td>
      <td>76.62</td>
      <td>76.62</td>
      <td>68.12</td>
      <td>68.12</td>
      <td>...</td>
      <td>81.59</td>
      <td>81.80</td>
      <td>82.05</td>
      <td>82.62</td>
      <td>82.73</td>
      <td>82.82</td>
      <td>0.40</td>
      <td>0.04</td>
      <td>0.27</td>
      <td>0.73</td>
    </tr>
  </tbody>
</table>
<p>319 rows × 142 columns</p>
</div>


Each month end row of `signals` is stamped at a real trading day that also appears in the daily frame, so forward filling aligns every month's weight onto the days that follow it, and leaves the month end row itself carrying its own signal.


```python
print(f"Signal rows: {len(signals)} monthly -> {len(signals_daily)} daily")
```

    Signal rows: 319 monthly -> 6677 daily


### Signal Strength (Trend Strength Indicator)

Signal strength is the model's calculation of how strongly it believes each fund is trending. This is our "trend strength indicator". A higher value indicates a stronger trend, meaning 1.0 indicates price is above every average in the grid, and 0.0 means it is below all of them. Reading across the funds shows how the model rotates across the asset classes/ETFs, and reading down a single column shows how gradually it enters or exits a position.


```python
signal_strength = signals[[f"{fund}_Signal_Strength" for fund in fund_list]].copy()
signal_strength.columns = fund_list

display(
    Markdown(f"Table {next(table_number)}: Signal Strength By Fund, Last 20 Months")
)
display(signal_strength[start_date:].tail(20))
```


Table 5: Signal Strength By Fund, Last 20 Months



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
      <th>EEM</th>
      <th>EFA</th>
      <th>GSG</th>
      <th>HYG</th>
      <th>IAU</th>
      <th>IEF</th>
      <th>IVV</th>
      <th>IYR</th>
      <th>LQD</th>
      <th>TLT</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2025-04-30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.80</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.90</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>2025-05-30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.80</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.90</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2025-06-30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.30</td>
      <td>1.00</td>
      <td>0.20</td>
    </tr>
    <tr>
      <th>2025-07-31</th>
      <td>1.00</td>
      <td>0.90</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.80</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.50</td>
      <td>1.00</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>2025-08-29</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>2025-09-30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2025-10-31</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.10</td>
      <td>1.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2025-11-28</th>
      <td>0.90</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2025-12-31</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.80</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.90</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.80</td>
      <td>0.60</td>
    </tr>
    <tr>
      <th>2026-01-30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.70</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.90</td>
      <td>0.40</td>
    </tr>
    <tr>
      <th>2026-02-27</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.90</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2026-03-31</th>
      <td>0.60</td>
      <td>0.60</td>
      <td>1.00</td>
      <td>0.50</td>
      <td>0.80</td>
      <td>0.40</td>
      <td>0.10</td>
      <td>0.00</td>
      <td>0.40</td>
      <td>0.20</td>
    </tr>
    <tr>
      <th>2026-04-30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.60</td>
      <td>0.30</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.30</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2026-05-29</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.90</td>
      <td>1.00</td>
      <td>0.40</td>
      <td>0.20</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>2026-06-30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.50</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.40</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.80</td>
    </tr>
    <tr>
      <th>2026-07-31</th>
      <td>0.70</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.90</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.90</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2026-08-31</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.50</td>
      <td>0.00</td>
      <td>1.00</td>
      <td>0.80</td>
      <td>0.00</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2026-09-30</th>
      <td>0.90</td>
      <td>0.60</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2026-10-30</th>
      <td>0.00</td>
      <td>0.50</td>
      <td>1.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.30</td>
      <td>0.80</td>
      <td>0.40</td>
      <td>0.20</td>
      <td>0.30</td>
    </tr>
    <tr>
      <th>2026-11-30</th>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.20</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.50</td>
      <td>0.30</td>
      <td>1.00</td>
      <td>0.30</td>
      <td>0.40</td>
    </tr>
  </tbody>
</table>
</div>



```python
plot_time_series(
    df=signal_strength[start_date:],
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Signal Strength By Fund (Fraction Of SMAs Price Is Trading Above)",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Signal Strength",
    y_format="Decimal",
    y_format_decimal_places=2,
    y_tick_spacing=0.1,
    y_tick_rotation=0,
    y_min=0,
    y_max=1,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)
```


    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_57_0.png)
    


The above plot shows the signal strength for each fund over time. It's difficult to decipher each individual fund's trend at a glance, but it provides an interesting view of where the model is "all in" or is holding mostly in cash.

## Backtest

### Execute Strategy

Running the strategy backtests the signals with the parameters set above, then builds the buy and hold benchmarks and summary statistics used in the results section.


```python
strategy.run()
strat = strategy.strat

print(f"Rows: {strat.shape[0]}, columns: {strat.shape[1]}")
print(f"Rebalances: {(strat['Rebalance'] == 'Yes').sum()}")

display(Markdown(f"Table {next(table_number)}: Trend Model Backtest Output"))
display(strat)
```

    Rows: 4681, columns: 96
    Rebalances: 224



Table 6: Trend Model Backtest Output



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
      <th>EEM_Adj_Close</th>
      <th>EEM_Target_Weight</th>
      <th>EEM_BA_Shares</th>
      <th>EEM_BA_$_Invested</th>
      <th>EFA_Adj_Close</th>
      <th>EFA_Target_Weight</th>
      <th>EFA_BA_Shares</th>
      <th>EFA_BA_$_Invested</th>
      <th>GSG_Adj_Close</th>
      <th>GSG_Target_Weight</th>
      <th>...</th>
      <th>IYR_AA_%_Invested</th>
      <th>LQD_AA_%_Invested</th>
      <th>TLT_AA_%_Invested</th>
      <th>Total_AA_%_Invested</th>
      <th>Cash_%</th>
      <th>Borrowing</th>
      <th>Return</th>
      <th>Cumulative_Return</th>
      <th>Cum_Total_Transaction_Costs</th>
      <th>Cum_Cash_Interest</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2008-04-30</th>
      <td>33.15</td>
      <td>0.10</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>43.46</td>
      <td>0.04</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>62.60</td>
      <td>0.10</td>
      <td>...</td>
      <td>0.08</td>
      <td>0.10</td>
      <td>0.06</td>
      <td>0.74</td>
      <td>0.26</td>
      <td>False</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>7.39</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2008-05-01</th>
      <td>33.50</td>
      <td>0.10</td>
      <td>30.15</td>
      <td>1009.89</td>
      <td>43.72</td>
      <td>0.04</td>
      <td>9.20</td>
      <td>402.13</td>
      <td>61.53</td>
      <td>0.10</td>
      <td>...</td>
      <td>0.08</td>
      <td>0.10</td>
      <td>0.06</td>
      <td>0.74</td>
      <td>0.26</td>
      <td>False</td>
      <td>0.00</td>
      <td>1.00</td>
      <td>7.39</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>2008-05-02</th>
      <td>33.82</td>
      <td>0.10</td>
      <td>30.15</td>
      <td>1019.56</td>
      <td>43.84</td>
      <td>0.04</td>
      <td>9.20</td>
      <td>403.24</td>
      <td>63.08</td>
      <td>0.10</td>
      <td>...</td>
      <td>0.08</td>
      <td>0.10</td>
      <td>0.06</td>
      <td>0.74</td>
      <td>0.26</td>
      <td>False</td>
      <td>0.00</td>
      <td>1.00</td>
      <td>7.39</td>
      <td>0.21</td>
    </tr>
    <tr>
      <th>2008-05-05</th>
      <td>33.79</td>
      <td>0.10</td>
      <td>30.15</td>
      <td>1018.81</td>
      <td>43.92</td>
      <td>0.04</td>
      <td>9.20</td>
      <td>403.92</td>
      <td>64.79</td>
      <td>0.10</td>
      <td>...</td>
      <td>0.08</td>
      <td>0.10</td>
      <td>0.06</td>
      <td>0.74</td>
      <td>0.26</td>
      <td>False</td>
      <td>0.00</td>
      <td>1.01</td>
      <td>7.39</td>
      <td>0.54</td>
    </tr>
    <tr>
      <th>2008-05-06</th>
      <td>34.17</td>
      <td>0.10</td>
      <td>30.15</td>
      <td>1030.19</td>
      <td>44.24</td>
      <td>0.04</td>
      <td>9.20</td>
      <td>406.93</td>
      <td>65.80</td>
      <td>0.10</td>
      <td>...</td>
      <td>0.08</td>
      <td>0.10</td>
      <td>0.06</td>
      <td>0.74</td>
      <td>0.26</td>
      <td>False</td>
      <td>0.00</td>
      <td>1.01</td>
      <td>7.39</td>
      <td>0.65</td>
    </tr>
    <tr>
      <th>...</th>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
    </tr>
    <tr>
      <th>2026-12-01</th>
      <td>60.42</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>101.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>33.26</td>
      <td>0.02</td>
      <td>...</td>
      <td>0.10</td>
      <td>0.03</td>
      <td>0.04</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>False</td>
      <td>-0.00</td>
      <td>2.40</td>
      <td>704.61</td>
      <td>1731.04</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>59.96</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>101.86</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>33.45</td>
      <td>0.02</td>
      <td>...</td>
      <td>0.10</td>
      <td>0.03</td>
      <td>0.04</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>False</td>
      <td>0.00</td>
      <td>2.40</td>
      <td>704.61</td>
      <td>1733.11</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>60.55</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>102.01</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>32.90</td>
      <td>0.02</td>
      <td>...</td>
      <td>0.10</td>
      <td>0.03</td>
      <td>0.04</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>False</td>
      <td>0.00</td>
      <td>2.40</td>
      <td>704.61</td>
      <td>1735.19</td>
    </tr>
    <tr>
      <th>2026-12-04</th>
      <td>59.13</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>101.56</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>32.56</td>
      <td>0.02</td>
      <td>...</td>
      <td>0.10</td>
      <td>0.03</td>
      <td>0.04</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>False</td>
      <td>0.00</td>
      <td>2.40</td>
      <td>704.61</td>
      <td>1737.28</td>
    </tr>
    <tr>
      <th>2026-12-07</th>
      <td>58.03</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>101.52</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>0.00</td>
      <td>32.01</td>
      <td>0.02</td>
      <td>...</td>
      <td>0.10</td>
      <td>0.03</td>
      <td>0.04</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>False</td>
      <td>-0.00</td>
      <td>2.40</td>
      <td>704.61</td>
      <td>1743.56</td>
    </tr>
  </tbody>
</table>
<p>4681 rows × 96 columns</p>
</div>


### Strategy Output

Each row records the portfolio twice. The before action (BA) columns hold the positions carried in from the previous day, marked at today's prices. The after action (AA) columns hold the positions once any rebalance trade has happened. This rebalance trade is assumed to take place at the closing price.


```python
display(
    Markdown(
        f"Table {next(table_number)}: Trend Model Backtest Output, Selected Columns"
    )
)
display(
    strat[
        [
            "Total_BA_$_Invested",
            "Cash_Interest",
            "Cash_BA",
            "Rebalance",
            "Total_AA_$_Invested",
            "Total_AA_%_Invested",
            "Cash_%",
            "Total_Value",
            "Return",
        ]
    ].tail()
)
```


Table 7: Trend Model Backtest Output, Selected Columns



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
      <th>Total_BA_$_Invested</th>
      <th>Cash_Interest</th>
      <th>Cash_BA</th>
      <th>Rebalance</th>
      <th>Total_AA_$_Invested</th>
      <th>Total_AA_%_Invested</th>
      <th>Cash_%</th>
      <th>Total_Value</th>
      <th>Return</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2026-12-01</th>
      <td>6443.14</td>
      <td>2.07</td>
      <td>17498.10</td>
      <td>No</td>
      <td>6443.14</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>23941.24</td>
      <td>-0.00</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>6455.26</td>
      <td>2.08</td>
      <td>17500.17</td>
      <td>No</td>
      <td>6455.26</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>23955.44</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>6455.05</td>
      <td>2.08</td>
      <td>17502.25</td>
      <td>No</td>
      <td>6455.05</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>23957.30</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2026-12-04</th>
      <td>6478.96</td>
      <td>2.08</td>
      <td>17504.34</td>
      <td>No</td>
      <td>6478.96</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>23983.30</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>2026-12-07</th>
      <td>6454.90</td>
      <td>6.29</td>
      <td>17510.62</td>
      <td>No</td>
      <td>6454.90</td>
      <td>0.27</td>
      <td>0.73</td>
      <td>23965.52</td>
      <td>-0.00</td>
    </tr>
  </tbody>
</table>
</div>


### Verifying The Accounting

Before trusting any of the performance numbers, it is worth confirming that the ledger actually balances. For every row, the total value must equal invested dollars plus cash, and the realized weights plus the cash weight must sum to one.


```python
value_identity = (
    (strat["Total_AA_$_Invested"] + strat["Cash_AA"] - strat["Total_Value"]).abs().max()
)

weight_identity = (
    (
        strat[[f"{fund}_AA_%_Invested" for fund in fund_list]].sum(axis=1)
        + strat["Cash_%"]
        - 1
    )
    .abs()
    .max()
)

print(f"Max error, value identity:  {value_identity:.2e}")
print(f"Max error, weight identity: {weight_identity:.2e}")
print(f"Min cash weight: {strat['Cash_%'].min():.4f}")
print(f"Max invested weight: {strat['Total_AA_%_Invested'].max():.4f}")
```

    Max error, value identity:  0.00e+00
    Max error, weight identity: 4.44e-16
    Min cash weight: 0.0000
    Max invested weight: 1.0000


## Results

### Buy & Hold Benchmarks

To measure the model, we build a buy and hold series for each fund, each starting with the same $10,000 on the same day, plus an equal weighted portfolio of all asset classes/ETFs, without any rebalancing.


```python
# Built by strategy.run(): each fund bought with the full starting cash, plus an
# equal weighted basket bought once on day one and left alone
comparison = strategy.comparison

display(
    Markdown(f"Table {next(table_number)}: Trend Model vs Buy & Hold Portfolio Values")
)
display(comparison.tail())
```


Table 8: Trend Model vs Buy & Hold Portfolio Values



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
      <th>Trend Model</th>
      <th>EEM Buy &amp; Hold</th>
      <th>EFA Buy &amp; Hold</th>
      <th>GSG Buy &amp; Hold</th>
      <th>HYG Buy &amp; Hold</th>
      <th>IAU Buy &amp; Hold</th>
      <th>IEF Buy &amp; Hold</th>
      <th>IVV Buy &amp; Hold</th>
      <th>IYR Buy &amp; Hold</th>
      <th>LQD Buy &amp; Hold</th>
      <th>TLT Buy &amp; Hold</th>
      <th>Equal Weight Buy &amp; Hold</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2026-12-01</th>
      <td>23941.24</td>
      <td>18228.50</td>
      <td>23241.63</td>
      <td>5313.10</td>
      <td>24124.42</td>
      <td>39195.28</td>
      <td>16018.99</td>
      <td>75084.79</td>
      <td>28122.28</td>
      <td>19907.52</td>
      <td>15119.48</td>
      <td>26435.60</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>23955.44</td>
      <td>18089.72</td>
      <td>23439.53</td>
      <td>5343.45</td>
      <td>24152.90</td>
      <td>39773.39</td>
      <td>15999.52</td>
      <td>75071.64</td>
      <td>28256.39</td>
      <td>19919.14</td>
      <td>15104.34</td>
      <td>26515.00</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>23957.30</td>
      <td>18267.72</td>
      <td>23474.05</td>
      <td>5255.59</td>
      <td>24152.90</td>
      <td>40628.97</td>
      <td>15995.98</td>
      <td>75102.99</td>
      <td>28334.62</td>
      <td>19930.75</td>
      <td>15117.59</td>
      <td>26626.12</td>
    </tr>
    <tr>
      <th>2026-12-04</th>
      <td>23983.30</td>
      <td>17839.31</td>
      <td>23370.49</td>
      <td>5201.28</td>
      <td>24159.23</td>
      <td>41120.36</td>
      <td>16082.70</td>
      <td>73982.26</td>
      <td>28616.82</td>
      <td>19983.01</td>
      <td>15238.73</td>
      <td>26559.42</td>
    </tr>
    <tr>
      <th>2026-12-07</th>
      <td>23965.52</td>
      <td>17507.45</td>
      <td>23361.29</td>
      <td>5113.42</td>
      <td>24099.11</td>
      <td>41074.11</td>
      <td>16098.62</td>
      <td>73268.15</td>
      <td>28482.71</td>
      <td>19977.20</td>
      <td>15261.44</td>
      <td>26424.35</td>
    </tr>
  </tbody>
</table>
</div>


### Portfolio Value

Here we plot the values of the trend following strategy and the buy and hold benchmarks over time - but the portfolio values certainly do not tell the whole story.


```python
plot_time_series(
    df=comparison,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Portfolio Value, Trend Model vs Buy & Hold, $10,000 Initial Allocation",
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
    emphasis_columns="Trend Model",
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)
```


    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_75_0.png)
    


### Drawdown

Drawdown is where a trend following model is supposed to shine, so this is one of the charts that arguably matters the most.


```python
# Each series' distance below its own running peak
drawdown = strategy.drawdown

plot_time_series(
    df=drawdown,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Drawdown, Trend Model vs Buy & Hold",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Drawdown",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing=0.1,
    y_tick_rotation=0,
    emphasis_columns="Trend Model",
    y_max=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)
```


    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_78_0.png)
    


### Portfolio Exposure

The exposure path shows the model's actual allocation action, and gives insight into the risk management that takes place as the model cycles in and out of trend strength.


```python
# Realized weight in each fund after rebalancing, plus the cash weight
exposure = strategy.exposure

plot_time_series(
    df=exposure,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Portfolio Exposure By Fund",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Weight",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing=0.1,
    y_tick_rotation=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)
```


    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_81_0.png)
    



```python
# Combined weight across all funds, plus the cash weight
total_exposure = strategy.total_exposure

plot_time_series(
    df=total_exposure,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Portfolio Exposure, Total Fund Value vs Cash",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Weight",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing=0.1,
    y_tick_rotation=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)
```


    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_82_0.png)
    


### Transaction Costs

Rebalancing monthly rather than daily keeps turnover low, but the cost is not zero and it does add up over time. This is what the model paid to trade over the full sample.


```python
print(f"Total transaction costs: ${strat['Cum_Total_Transaction_Costs'].iloc[-1]:,.2f}")
print(f"Total cash interest earned: ${strat['Cum_Cash_Interest'].iloc[-1]:,.2f}")
print(f"Final portfolio value: ${strat['Total_Value'].iloc[-1]:,.2f}")
```

    Total transaction costs: $704.61
    Total cash interest earned: $1,743.56
    Final portfolio value: $23,965.52


### Summary Statistics

Finally, here we calculate the high level summary stats for the trend following strategy and the buy and hold benchmarks.


```python
pandas_set_decimal_places(3)

sum_stats = strategy.sum_stats

display(
    Markdown(
        f"Table {next(table_number)}: Trend Model vs Buy & Hold Summary Statistics"
    )
)
display(
    sum_stats[
        [
            "Annual Mean Return (Arithmetic)",
            "Annualized Volatility",
            "Annualized Sharpe Ratio",
            "CAGR (Geometric)",
            "Max Drawdown",
            "Calendar Days to Recovery",
            "MAR Ratio",
        ]
    ]
)
```


Table 9: Trend Model vs Buy & Hold Summary Statistics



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
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>Calendar Days to Recovery</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>0.049</td>
      <td>0.059</td>
      <td>0.825</td>
      <td>0.048</td>
      <td>-0.076</td>
      <td>112.000</td>
      <td>0.637</td>
    </tr>
    <tr>
      <th>EEM Buy &amp; Hold</th>
      <td>0.068</td>
      <td>0.276</td>
      <td>0.247</td>
      <td>0.031</td>
      <td>-0.643</td>
      <td>862.000</td>
      <td>0.048</td>
    </tr>
    <tr>
      <th>EFA Buy &amp; Hold</th>
      <td>0.069</td>
      <td>0.217</td>
      <td>0.319</td>
      <td>0.047</td>
      <td>-0.583</td>
      <td>1684.000</td>
      <td>0.080</td>
    </tr>
    <tr>
      <th>GSG Buy &amp; Hold</th>
      <td>-0.008</td>
      <td>0.236</td>
      <td>-0.035</td>
      <td>-0.035</td>
      <td>-0.896</td>
      <td>NaN</td>
      <td>-0.040</td>
    </tr>
    <tr>
      <th>HYG Buy &amp; Hold</th>
      <td>0.053</td>
      <td>0.109</td>
      <td>0.489</td>
      <td>0.049</td>
      <td>-0.342</td>
      <td>376.000</td>
      <td>0.142</td>
    </tr>
    <tr>
      <th>IAU Buy &amp; Hold</th>
      <td>0.093</td>
      <td>0.182</td>
      <td>0.509</td>
      <td>0.079</td>
      <td>-0.451</td>
      <td>1684.000</td>
      <td>0.175</td>
    </tr>
    <tr>
      <th>IEF Buy &amp; Hold</th>
      <td>0.028</td>
      <td>0.069</td>
      <td>0.406</td>
      <td>0.026</td>
      <td>-0.239</td>
      <td>NaN</td>
      <td>0.109</td>
    </tr>
    <tr>
      <th>IVV Buy &amp; Hold</th>
      <td>0.126</td>
      <td>0.196</td>
      <td>0.647</td>
      <td>0.113</td>
      <td>-0.515</td>
      <td>711.000</td>
      <td>0.220</td>
    </tr>
    <tr>
      <th>IYR Buy &amp; Hold</th>
      <td>0.097</td>
      <td>0.283</td>
      <td>0.341</td>
      <td>0.058</td>
      <td>-0.675</td>
      <td>782.000</td>
      <td>0.086</td>
    </tr>
    <tr>
      <th>LQD Buy &amp; Hold</th>
      <td>0.041</td>
      <td>0.089</td>
      <td>0.464</td>
      <td>0.038</td>
      <td>-0.250</td>
      <td>NaN</td>
      <td>0.152</td>
    </tr>
    <tr>
      <th>TLT Buy &amp; Hold</th>
      <td>0.034</td>
      <td>0.152</td>
      <td>0.226</td>
      <td>0.023</td>
      <td>-0.484</td>
      <td>NaN</td>
      <td>0.048</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>0.058</td>
      <td>0.102</td>
      <td>0.563</td>
      <td>0.054</td>
      <td>-0.329</td>
      <td>680.000</td>
      <td>0.163</td>
    </tr>
  </tbody>
</table>
</div>


There are a couple of important takeaways from the summary stats. The trend model is:

* 1st by Sharpe Ratio
* 6th by CAGR (Geometric)
* 1st by Max Drawdown
* 1st by Calendar Days to Recovery
* 1st by MAR Ratio (and it's not even close)

This tells us that the trend model excels in risk-adjusted performance.

## Sensitivity

Next, we will analyze the sensitivity of the trend model to some of the key parameters, and how adjusting those might impact its performance.

### Rebalance Interval And Transaction Costs

Here we test a series of different rebalance intervals along with a corresponding set of transaction cost assumptions.


```python
# Re-run the backtest for every combination, reusing the signals from above
sensitivity = strategy.sweep(
    {
        "rebal_interval": [5, 10, 21, 42, 63, "ME"],
        "trans_cost_pct": [0.0, 0.001, 0.0025],
    }
)[
    [
        "Rebalance Interval",
        "Transaction Cost",
        "CAGR",
        "Volatility",
        "Sharpe",
        "Max Drawdown",
        "Final Value",
        "Total Costs",
    ]
]

display(
    Markdown(
        f"Table {next(table_number)}: Rebalance Interval And Transaction Cost Sensitivity"
    )
)
display(sensitivity)
```


Table 10: Rebalance Interval And Transaction Cost Sensitivity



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
      <th>Rebalance Interval</th>
      <th>Transaction Cost</th>
      <th>CAGR</th>
      <th>Volatility</th>
      <th>Sharpe</th>
      <th>Max Drawdown</th>
      <th>Final Value</th>
      <th>Total Costs</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>5</td>
      <td>0.000</td>
      <td>0.044</td>
      <td>0.060</td>
      <td>0.750</td>
      <td>-0.082</td>
      <td>22267.587</td>
      <td>0.000</td>
    </tr>
    <tr>
      <th>1</th>
      <td>5</td>
      <td>0.001</td>
      <td>0.041</td>
      <td>0.060</td>
      <td>0.704</td>
      <td>-0.084</td>
      <td>21155.702</td>
      <td>733.515</td>
    </tr>
    <tr>
      <th>2</th>
      <td>5</td>
      <td>0.003</td>
      <td>0.037</td>
      <td>0.060</td>
      <td>0.635</td>
      <td>-0.088</td>
      <td>19590.776</td>
      <td>1757.389</td>
    </tr>
    <tr>
      <th>3</th>
      <td>10</td>
      <td>0.000</td>
      <td>0.042</td>
      <td>0.060</td>
      <td>0.714</td>
      <td>-0.098</td>
      <td>21523.732</td>
      <td>0.000</td>
    </tr>
    <tr>
      <th>4</th>
      <td>10</td>
      <td>0.001</td>
      <td>0.039</td>
      <td>0.060</td>
      <td>0.672</td>
      <td>-0.101</td>
      <td>20503.100</td>
      <td>669.392</td>
    </tr>
    <tr>
      <th>5</th>
      <td>10</td>
      <td>0.003</td>
      <td>0.035</td>
      <td>0.060</td>
      <td>0.607</td>
      <td>-0.105</td>
      <td>19061.850</td>
      <td>1607.447</td>
    </tr>
    <tr>
      <th>6</th>
      <td>21</td>
      <td>0.000</td>
      <td>0.048</td>
      <td>0.060</td>
      <td>0.813</td>
      <td>-0.080</td>
      <td>23988.944</td>
      <td>0.000</td>
    </tr>
    <tr>
      <th>7</th>
      <td>21</td>
      <td>0.001</td>
      <td>0.046</td>
      <td>0.060</td>
      <td>0.775</td>
      <td>-0.083</td>
      <td>22950.886</td>
      <td>666.505</td>
    </tr>
    <tr>
      <th>8</th>
      <td>21</td>
      <td>0.003</td>
      <td>0.042</td>
      <td>0.060</td>
      <td>0.716</td>
      <td>-0.086</td>
      <td>21476.999</td>
      <td>1605.739</td>
    </tr>
    <tr>
      <th>9</th>
      <td>42</td>
      <td>0.000</td>
      <td>0.052</td>
      <td>0.063</td>
      <td>0.835</td>
      <td>-0.085</td>
      <td>25436.831</td>
      <td>0.000</td>
    </tr>
    <tr>
      <th>10</th>
      <td>42</td>
      <td>0.001</td>
      <td>0.050</td>
      <td>0.063</td>
      <td>0.809</td>
      <td>-0.086</td>
      <td>24644.888</td>
      <td>493.142</td>
    </tr>
    <tr>
      <th>11</th>
      <td>42</td>
      <td>0.003</td>
      <td>0.047</td>
      <td>0.063</td>
      <td>0.769</td>
      <td>-0.087</td>
      <td>23502.578</td>
      <td>1200.489</td>
    </tr>
    <tr>
      <th>12</th>
      <td>63</td>
      <td>0.000</td>
      <td>0.052</td>
      <td>0.065</td>
      <td>0.819</td>
      <td>-0.158</td>
      <td>25702.515</td>
      <td>0.000</td>
    </tr>
    <tr>
      <th>13</th>
      <td>63</td>
      <td>0.001</td>
      <td>0.051</td>
      <td>0.065</td>
      <td>0.798</td>
      <td>-0.158</td>
      <td>25052.352</td>
      <td>397.729</td>
    </tr>
    <tr>
      <th>14</th>
      <td>63</td>
      <td>0.003</td>
      <td>0.049</td>
      <td>0.065</td>
      <td>0.767</td>
      <td>-0.158</td>
      <td>24107.515</td>
      <td>973.213</td>
    </tr>
    <tr>
      <th>15</th>
      <td>ME</td>
      <td>0.000</td>
      <td>0.051</td>
      <td>0.059</td>
      <td>0.865</td>
      <td>-0.075</td>
      <td>25072.736</td>
      <td>0.000</td>
    </tr>
    <tr>
      <th>16</th>
      <td>ME</td>
      <td>0.001</td>
      <td>0.048</td>
      <td>0.059</td>
      <td>0.825</td>
      <td>-0.076</td>
      <td>23965.522</td>
      <td>704.611</td>
    </tr>
    <tr>
      <th>17</th>
      <td>ME</td>
      <td>0.003</td>
      <td>0.044</td>
      <td>0.059</td>
      <td>0.763</td>
      <td>-0.079</td>
      <td>22395.106</td>
      <td>1695.910</td>
    </tr>
  </tbody>
</table>
</div>


The transaction cost assumption behaves more or less as expected. Every column of the table gets worse as the cost rises, and the intervals that trade most are impacted the most.

The rebalance interval is more interesting, because the signal as constructed only changes once a month. That gives the schedule a natural optimum around one month, and both directions away from it are worse for different reasons.

Rebalancing every 5 or 10 trading days means trading four to six times a month on target that has not moved. It pays costs to do it, and it also surrenders the within-month drift that lets a winning position grow, which is the mechanism a trend model is supposed to exploit.

Stretching the other way is worse still. At 63 trading days, roughly a quarter, the portfolio holds an allocation that grows stale, and the worst drawdown more than doubles from 8% to 18%. The whole point of the signal is to reduce exposure as trends break, and trading quarterly throws away two thirds of the signal's updates.

The intervals that sit near the signal's own frequency, 21 days, 42 days, and the month end schedule, all land in a narrow and much closer band. The month end schedule is the one that is actually implementable as a rule, and it is the one the model uses.

### Moving Average Array

The array of lookback moving averages is another area of potential sensitivity. An array of shorter lookbacks reacts faster and likely trades more due to short term volatility, whereas an array of longer lookbacks is slower and likely to trade less. Here we compare several different combinations, including the full 1 to 12 month range, several narrower bands of short, medium, and long lookbacks, and a single 10 month average as the simplest version of the same idea. Ten months is the month end analogue of the 200 day average, which is the form this rule often takes in the literature.


```python
grid_definitions = {
    "Full (1 to 12 months)": list(range(1, 13)),
    "Short (1 to 3 months)": list(range(1, 4)),
    "Short-Medium (4 to 6 months)": list(range(4, 7)),
    "Medium-Long (7 to 9 months)": list(range(7, 10)),
    "Long (10 to 12 months)": list(range(10, 13)),
    "Single 10 month": [10],
}

# Hold every grid to the warm-up requirement of the slowest one so the
# comparison is run over an identical sample
common_start = strategy.start_date_for(max(grid_definitions.values(), key=max))

print(f"Common start date for all grids: {common_start}")

# Regenerate the signals and re-run the backtest once per grid
grid_comparison = strategy.sweep(
    {"ma_list": list(grid_definitions.values())}, start_date=common_start
)
grid_comparison.insert(0, "Grid", list(grid_definitions))
grid_comparison["Averages"] = grid_comparison["MA List"].apply(len)
grid_comparison["Shortest Span"] = grid_comparison["MA List"].apply(min)
grid_comparison["Longest Span"] = grid_comparison["MA List"].apply(max)
grid_comparison = grid_comparison[
    [
        "Grid",
        "Averages",
        "Shortest Span",
        "Longest Span",
        "CAGR",
        "Volatility",
        "Sharpe",
        "Max Drawdown",
        "Total Costs",
    ]
]

display(Markdown(f"Table {next(table_number)}: Moving Average Array Comparison"))
display(grid_comparison)
```

    Common start date for all grids: 2008-04-30



Table 11: Moving Average Array Comparison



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
      <th>Grid</th>
      <th>Averages</th>
      <th>Shortest Span</th>
      <th>Longest Span</th>
      <th>CAGR</th>
      <th>Volatility</th>
      <th>Sharpe</th>
      <th>Max Drawdown</th>
      <th>Total Costs</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>Full (1 to 12 months)</td>
      <td>12</td>
      <td>1</td>
      <td>12</td>
      <td>0.044</td>
      <td>0.054</td>
      <td>0.837</td>
      <td>-0.071</td>
      <td>678.508</td>
    </tr>
    <tr>
      <th>1</th>
      <td>Short (1 to 3 months)</td>
      <td>3</td>
      <td>1</td>
      <td>3</td>
      <td>0.032</td>
      <td>0.041</td>
      <td>0.785</td>
      <td>-0.072</td>
      <td>773.975</td>
    </tr>
    <tr>
      <th>2</th>
      <td>Short-Medium (4 to 6 months)</td>
      <td>3</td>
      <td>4</td>
      <td>6</td>
      <td>0.049</td>
      <td>0.061</td>
      <td>0.819</td>
      <td>-0.088</td>
      <td>854.525</td>
    </tr>
    <tr>
      <th>3</th>
      <td>Medium-Long (7 to 9 months)</td>
      <td>3</td>
      <td>7</td>
      <td>9</td>
      <td>0.051</td>
      <td>0.061</td>
      <td>0.839</td>
      <td>-0.081</td>
      <td>664.491</td>
    </tr>
    <tr>
      <th>4</th>
      <td>Long (10 to 12 months)</td>
      <td>3</td>
      <td>10</td>
      <td>12</td>
      <td>0.045</td>
      <td>0.062</td>
      <td>0.739</td>
      <td>-0.087</td>
      <td>541.746</td>
    </tr>
    <tr>
      <th>5</th>
      <td>Single 10 month</td>
      <td>1</td>
      <td>10</td>
      <td>10</td>
      <td>0.046</td>
      <td>0.062</td>
      <td>0.755</td>
      <td>-0.089</td>
      <td>579.906</td>
    </tr>
  </tbody>
</table>
</div>


Several observations can be made from the comparison, and there are contrasts at the extremes.

The shortest array, 1 to 3 months, has the lowest return by a wide margin at 3.2%, while paying the second highest amount in trading costs. It reacts to noise, trades on it, and gets whipsawed.

The longest array, 10 to 12 months, is not the answer either. Its Sharpe of 0.739 is actually the worst of the set and it takes the second deepest drawdown at 8.7%, because an array that slow is still fully invested well into a selloff.

The middle of the range does best. The 7 to 9 month band posts the highest Sharpe at 0.839, and the 4 to 6 month band is close behind at 0.819, with the highest return values.

The single 10 month average, the month end analogue of the 200 day rule, has the worst drawdown at 8.9%, but still returns higher than the short, long, or full ranges. 

The broad 1 to 12 month array has the  shallowest drawdown of all at 7.1%.

With those observations, let's add one more scenario - the 3 to 12 month array, which drops only the fastest two averages and is the array this model uses above.


```python
grid_definitions = {
    "Full (1 to 12 months)": list(range(1, 13)),
    "Short (1 to 3 months)": list(range(1, 4)),
    "Short-Medium (4 to 6 months)": list(range(4, 7)),
    "Medium-Long (7 to 9 months)": list(range(7, 10)),
    "Long (10 to 12 months)": list(range(10, 13)),
    "Single 10 month": [10],
    "Base (3 to 12 months)": list(range(3, 13)),
}

# Hold every grid to the warm-up requirement of the slowest one so the
# comparison is run over an identical sample
common_start = strategy.start_date_for(max(grid_definitions.values(), key=max))

print(f"Common start date for all grids: {common_start}")

# Regenerate the signals and re-run the backtest once per grid
grid_comparison = strategy.sweep(
    {"ma_list": list(grid_definitions.values())}, start_date=common_start
)
grid_comparison.insert(0, "Grid", list(grid_definitions))
grid_comparison["Averages"] = grid_comparison["MA List"].apply(len)
grid_comparison["Shortest Span"] = grid_comparison["MA List"].apply(min)
grid_comparison["Longest Span"] = grid_comparison["MA List"].apply(max)
grid_comparison = grid_comparison[
    [
        "Grid",
        "Averages",
        "Shortest Span",
        "Longest Span",
        "CAGR",
        "Volatility",
        "Sharpe",
        "Max Drawdown",
        "Total Costs",
    ]
]

display(
    Markdown(
        f"Table {next(table_number)}: Moving Average Array Comparison, Including The Base Array"
    )
)
display(grid_comparison)
```

    Common start date for all grids: 2008-04-30



Table 12: Moving Average Array Comparison, Including The Base Array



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
      <th>Grid</th>
      <th>Averages</th>
      <th>Shortest Span</th>
      <th>Longest Span</th>
      <th>CAGR</th>
      <th>Volatility</th>
      <th>Sharpe</th>
      <th>Max Drawdown</th>
      <th>Total Costs</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>Full (1 to 12 months)</td>
      <td>12</td>
      <td>1</td>
      <td>12</td>
      <td>0.044</td>
      <td>0.054</td>
      <td>0.837</td>
      <td>-0.071</td>
      <td>678.508</td>
    </tr>
    <tr>
      <th>1</th>
      <td>Short (1 to 3 months)</td>
      <td>3</td>
      <td>1</td>
      <td>3</td>
      <td>0.032</td>
      <td>0.041</td>
      <td>0.785</td>
      <td>-0.072</td>
      <td>773.975</td>
    </tr>
    <tr>
      <th>2</th>
      <td>Short-Medium (4 to 6 months)</td>
      <td>3</td>
      <td>4</td>
      <td>6</td>
      <td>0.049</td>
      <td>0.061</td>
      <td>0.819</td>
      <td>-0.088</td>
      <td>854.525</td>
    </tr>
    <tr>
      <th>3</th>
      <td>Medium-Long (7 to 9 months)</td>
      <td>3</td>
      <td>7</td>
      <td>9</td>
      <td>0.051</td>
      <td>0.061</td>
      <td>0.839</td>
      <td>-0.081</td>
      <td>664.491</td>
    </tr>
    <tr>
      <th>4</th>
      <td>Long (10 to 12 months)</td>
      <td>3</td>
      <td>10</td>
      <td>12</td>
      <td>0.045</td>
      <td>0.062</td>
      <td>0.739</td>
      <td>-0.087</td>
      <td>541.746</td>
    </tr>
    <tr>
      <th>5</th>
      <td>Single 10 month</td>
      <td>1</td>
      <td>10</td>
      <td>10</td>
      <td>0.046</td>
      <td>0.062</td>
      <td>0.755</td>
      <td>-0.089</td>
      <td>579.906</td>
    </tr>
    <tr>
      <th>6</th>
      <td>Base (3 to 12 months)</td>
      <td>10</td>
      <td>3</td>
      <td>12</td>
      <td>0.048</td>
      <td>0.059</td>
      <td>0.825</td>
      <td>-0.076</td>
      <td>704.611</td>
    </tr>
  </tbody>
</table>
</div>


The 3 to 12 month array lands where we would want it to, at a Sharpe of 0.824, with a 7.6% drawdown, close to the best of the narrow bands without betting the portfolio on any one of them. The full 1 to 12 month array edges it out, with a marginally higher Sharpe of 0.837 and a shallower 7.1% drawdown. The gap is small enough to be noise over a single 18 year sample, and the 3 to 12 month array avoids the one and two month averages that the short band showed to be the most whipsaw-prone and the most expensive to trade.

### Leverage

The model spends much of the time partially in cash, as we saw from above, and this is the default behavior of the strategy when the trends appear weak. How much of the time? Let's quickly check.


```python
print("Mean portfolio cash allocation:", f"{strat['Cash_%'].mean():,.2f}")
```

    Mean portfolio cash allocation: 0.36


So the portfolio has a mean cash allocation of 36%, meaning that at any point in time only 64% of it is actually invested in return-generating assets.

If we were to apply leverage to the portfolio, then that would reduce the cash allocation, but also might incur borrowing fees when the portfolio is actually short on cash and is nearly or fully allocated.

Here we run a few scenarios of different leverage factors to see how they impact the portfolio's cash allocation and overall exposure, and if there is an optimal leverage ratio.

Note that we set the borrow rate above in the strategy parameters section. Borrowed money is charged the 3 month bill rate plus a 150 basis point spread, roughly what a retail broker charges over its benchmark, so the cost of leverage is paid honestly rather than assumed away.


```python
# Re-run the backtest at each leverage factor, reusing the signals from above
leverage_comparison = strategy.sweep({"leverage": [1.0, 1.1, 1.25, 1.5, 1.75, 2.0]})[
    [
        "Leverage",
        "Mean Gross Exposure",
        "Mean Cash Allocation",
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
]

display(Markdown(f"Table {next(table_number)}: Leverage Sensitivity"))
display(leverage_comparison)
```


Table 13: Leverage Sensitivity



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
      <th>Mean Cash Allocation</th>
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
      <td>0.642</td>
      <td>0.358</td>
      <td>0.000</td>
      <td>0.048</td>
      <td>0.059</td>
      <td>0.825</td>
      <td>-0.076</td>
      <td>0.637</td>
      <td>1743.563</td>
      <td>0.000</td>
      <td>23965.522</td>
    </tr>
    <tr>
      <th>1</th>
      <td>1.100</td>
      <td>0.706</td>
      <td>0.294</td>
      <td>0.141</td>
      <td>0.051</td>
      <td>0.065</td>
      <td>0.801</td>
      <td>-0.083</td>
      <td>0.619</td>
      <td>1509.648</td>
      <td>-73.368</td>
      <td>25333.170</td>
    </tr>
    <tr>
      <th>2</th>
      <td>1.250</td>
      <td>0.802</td>
      <td>0.198</td>
      <td>0.311</td>
      <td>0.056</td>
      <td>0.074</td>
      <td>0.768</td>
      <td>-0.094</td>
      <td>0.590</td>
      <td>1265.605</td>
      <td>-479.805</td>
      <td>27314.310</td>
    </tr>
    <tr>
      <th>3</th>
      <td>1.500</td>
      <td>0.962</td>
      <td>0.038</td>
      <td>0.526</td>
      <td>0.062</td>
      <td>0.089</td>
      <td>0.721</td>
      <td>-0.113</td>
      <td>0.548</td>
      <td>1048.304</td>
      <td>-1760.127</td>
      <td>30535.300</td>
    </tr>
    <tr>
      <th>4</th>
      <td>1.750</td>
      <td>1.122</td>
      <td>-0.122</td>
      <td>0.639</td>
      <td>0.068</td>
      <td>0.104</td>
      <td>0.684</td>
      <td>-0.132</td>
      <td>0.515</td>
      <td>908.239</td>
      <td>-3522.361</td>
      <td>33804.030</td>
    </tr>
    <tr>
      <th>5</th>
      <td>2.000</td>
      <td>1.282</td>
      <td>-0.282</td>
      <td>0.688</td>
      <td>0.073</td>
      <td>0.119</td>
      <td>0.656</td>
      <td>-0.150</td>
      <td>0.489</td>
      <td>809.000</td>
      <td>-5700.842</td>
      <td>37179.781</td>
    </tr>
  </tbody>
</table>
</div>


The leverage effect behaves exactly as intended:

* A uniform increase in return, at 2x leverage the return is roughly 1.5x that of 1x leverage
* The volatility doubles from 1x to 2x leverage
* The Sharpe ratio declines with increasing leverage
* The drawdown also worsens with the increasing leverage

The borrowing costs truly seem to be the drag on performance for leveraged portfolios, but it does seem worth considering leverage at the 1.25x or 1.5x levels, where the mean gross exposure is hovering at or just under 1.0. While the additional return may not fully compensate for the increased risk and costs, it could still be an attractive option for investors willing to accept higher volatility. Let's quickly rerun the entire strategy, with 2.0x leverage, and see where it compares.

#### 2.0x Leverage Strategy


```python
# Modify leverage ratio
leverage = 2.0

# Rerun strategy
strategy = TrendFollowingStrategy(
    fund_list=fund_list,
    fund_weights=fund_weights,
    ma_type=ma_type,
    ma_list=ma_list,
    cash_rate=cash_rate,
    starting_cash=starting_cash,
    cash_contrib=cash_contrib,
    rebal_interval=rebal_interval,
    trans_cost_pct=trans_cost_pct,
    leverage=leverage,
    borrow_spread=borrow_spread,
    label="Diversified",
    data_dir=DATA_DIR,
    pull_data=True,
    export=True,
)

# Generate signals
signals, signals_daily = strategy.generate_signals()

# Run the strategy
strategy.run()

# Build B&H comparion
comparison = strategy.comparison

display(
    Markdown(
        f"Table {next(table_number)}: Trend Model (2.0x Leverage) vs Buy & Hold Portfolio Values"
    )
)
display(comparison.tail())
```


Table 14: Trend Model (2.0x Leverage) vs Buy & Hold Portfolio Values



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
      <th>Trend Model</th>
      <th>EEM Buy &amp; Hold</th>
      <th>EFA Buy &amp; Hold</th>
      <th>GSG Buy &amp; Hold</th>
      <th>HYG Buy &amp; Hold</th>
      <th>IAU Buy &amp; Hold</th>
      <th>IEF Buy &amp; Hold</th>
      <th>IVV Buy &amp; Hold</th>
      <th>IYR Buy &amp; Hold</th>
      <th>LQD Buy &amp; Hold</th>
      <th>TLT Buy &amp; Hold</th>
      <th>Equal Weight Buy &amp; Hold</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2026-12-01</th>
      <td>37131.055</td>
      <td>18228.502</td>
      <td>23241.626</td>
      <td>5313.099</td>
      <td>24124.431</td>
      <td>39195.284</td>
      <td>16018.990</td>
      <td>75084.799</td>
      <td>28122.278</td>
      <td>19907.524</td>
      <td>15119.481</td>
      <td>26435.601</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>37170.726</td>
      <td>18089.722</td>
      <td>23439.525</td>
      <td>5343.451</td>
      <td>24152.910</td>
      <td>39773.385</td>
      <td>15999.525</td>
      <td>75071.649</td>
      <td>28256.392</td>
      <td>19919.138</td>
      <td>15104.340</td>
      <td>26515.004</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>37172.093</td>
      <td>18267.723</td>
      <td>23474.043</td>
      <td>5255.591</td>
      <td>24152.910</td>
      <td>40628.973</td>
      <td>15995.985</td>
      <td>75103.005</td>
      <td>28334.628</td>
      <td>19930.751</td>
      <td>15117.589</td>
      <td>26626.120</td>
    </tr>
    <tr>
      <th>2026-12-04</th>
      <td>37248.403</td>
      <td>17839.314</td>
      <td>23370.490</td>
      <td>5201.278</td>
      <td>24159.238</td>
      <td>41120.358</td>
      <td>16082.698</td>
      <td>73982.274</td>
      <td>28616.827</td>
      <td>19983.012</td>
      <td>15238.726</td>
      <td>26559.422</td>
    </tr>
    <tr>
      <th>2026-12-07</th>
      <td>37179.816</td>
      <td>17507.448</td>
      <td>23361.285</td>
      <td>5113.418</td>
      <td>24099.118</td>
      <td>41074.114</td>
      <td>16098.625</td>
      <td>73268.164</td>
      <td>28482.713</td>
      <td>19977.205</td>
      <td>15261.439</td>
      <td>26424.353</td>
    </tr>
  </tbody>
</table>
</div>



```python
plot_time_series(
    df=comparison,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Portfolio Value, Trend Model (2.0x Leverage) vs Buy & Hold, $10,000 Initial Allocation",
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
    emphasis_columns="Trend Model",
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

# Each series' distance below its own running peak
drawdown = strategy.drawdown

plot_time_series(
    df=drawdown,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Drawdown, Trend Model (2.0x Leverage) vs Buy & Hold",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Drawdown",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing=0.1,
    y_tick_rotation=0,
    emphasis_columns="Trend Model",
    y_max=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

# Realized weight in each fund after rebalancing, plus the cash weight
exposure = strategy.exposure

plot_time_series(
    df=exposure,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Portfolio Exposure By Fund (2.0x Leverage)",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Weight",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing=0.1,
    y_tick_rotation=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

# Combined weight across all funds, plus the cash weight
total_exposure = strategy.total_exposure

plot_time_series(
    df=total_exposure,
    plot_start_date=None,
    plot_end_date=None,
    plot_columns="All",
    title=f"Figure {next(figure_number)}: Portfolio Exposure, Total Fund Value vs Cash (2.0x Leverage)",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=2,
    x_tick_start=None,
    x_tick_rotation=0,
    y_label="Weight",
    y_format="Percentage",
    y_format_decimal_places=0,
    y_tick_spacing="Auto",
    y_tick_rotation=0,
    caption=f"Data Source: Yahoo Finance, Analysis by the Author",
)

pandas_set_decimal_places(3)

sum_stats = strategy.sum_stats

display(
    Markdown(
        f"Table {next(table_number)}: Trend Model (2.0x Leverage) vs Buy & Hold Summary Statistics"
    )
)
display(
    sum_stats[
        [
            "Annual Mean Return (Arithmetic)",
            "Annualized Volatility",
            "Annualized Sharpe Ratio",
            "CAGR (Geometric)",
            "Max Drawdown",
            "Calendar Days to Recovery",
            "MAR Ratio",
        ]
    ]
)
```


    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_110_0.png)
    



    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_110_1.png)
    



    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_110_2.png)
    



    
![png](multi-asset-trend-following-part-1_files/multi-asset-trend-following-part-1_110_3.png)
    



Table 15: Trend Model (2.0x Leverage) vs Buy & Hold Summary Statistics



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
      <th>Annual Mean Return (Arithmetic)</th>
      <th>Annualized Volatility</th>
      <th>Annualized Sharpe Ratio</th>
      <th>CAGR (Geometric)</th>
      <th>Max Drawdown</th>
      <th>Calendar Days to Recovery</th>
      <th>MAR Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Trend Model</th>
      <td>0.078</td>
      <td>0.119</td>
      <td>0.656</td>
      <td>0.073</td>
      <td>-0.150</td>
      <td>118.000</td>
      <td>0.489</td>
    </tr>
    <tr>
      <th>EEM Buy &amp; Hold</th>
      <td>0.068</td>
      <td>0.276</td>
      <td>0.247</td>
      <td>0.031</td>
      <td>-0.643</td>
      <td>862.000</td>
      <td>0.048</td>
    </tr>
    <tr>
      <th>EFA Buy &amp; Hold</th>
      <td>0.069</td>
      <td>0.217</td>
      <td>0.319</td>
      <td>0.047</td>
      <td>-0.583</td>
      <td>1684.000</td>
      <td>0.080</td>
    </tr>
    <tr>
      <th>GSG Buy &amp; Hold</th>
      <td>-0.008</td>
      <td>0.236</td>
      <td>-0.035</td>
      <td>-0.035</td>
      <td>-0.896</td>
      <td>NaN</td>
      <td>-0.040</td>
    </tr>
    <tr>
      <th>HYG Buy &amp; Hold</th>
      <td>0.053</td>
      <td>0.109</td>
      <td>0.489</td>
      <td>0.049</td>
      <td>-0.342</td>
      <td>376.000</td>
      <td>0.142</td>
    </tr>
    <tr>
      <th>IAU Buy &amp; Hold</th>
      <td>0.093</td>
      <td>0.182</td>
      <td>0.509</td>
      <td>0.079</td>
      <td>-0.451</td>
      <td>1684.000</td>
      <td>0.175</td>
    </tr>
    <tr>
      <th>IEF Buy &amp; Hold</th>
      <td>0.028</td>
      <td>0.069</td>
      <td>0.406</td>
      <td>0.026</td>
      <td>-0.239</td>
      <td>NaN</td>
      <td>0.109</td>
    </tr>
    <tr>
      <th>IVV Buy &amp; Hold</th>
      <td>0.126</td>
      <td>0.196</td>
      <td>0.647</td>
      <td>0.113</td>
      <td>-0.515</td>
      <td>711.000</td>
      <td>0.220</td>
    </tr>
    <tr>
      <th>IYR Buy &amp; Hold</th>
      <td>0.097</td>
      <td>0.283</td>
      <td>0.341</td>
      <td>0.058</td>
      <td>-0.675</td>
      <td>782.000</td>
      <td>0.086</td>
    </tr>
    <tr>
      <th>LQD Buy &amp; Hold</th>
      <td>0.041</td>
      <td>0.089</td>
      <td>0.464</td>
      <td>0.038</td>
      <td>-0.250</td>
      <td>NaN</td>
      <td>0.152</td>
    </tr>
    <tr>
      <th>TLT Buy &amp; Hold</th>
      <td>0.034</td>
      <td>0.152</td>
      <td>0.226</td>
      <td>0.023</td>
      <td>-0.484</td>
      <td>NaN</td>
      <td>0.048</td>
    </tr>
    <tr>
      <th>Equal Weight Buy &amp; Hold</th>
      <td>0.058</td>
      <td>0.102</td>
      <td>0.563</td>
      <td>0.054</td>
      <td>-0.329</td>
      <td>680.000</td>
      <td>0.163</td>
    </tr>
  </tbody>
</table>
</div>


## Conclusions

We can summarize this exercise with a couple of key points.

First, the model does what it was intended for - it reduces portfolio volatility and drawdowns, and provides a much smoother ride for investors. This is clear from the MAR ratio.

Second, the reduction in volatility comes at the expense of return. We see this throughout the backtest, where the trend model consistently underperforms specific assets from the buy & hold portfolio in terms of total return. Notably, the model (at 2.0x leverage - to be clear) does outperform the equal weight portfolio, with 1.5x it's return and half the drawdown. Note that we are not rebalanceing the equal weight portfolio, which would further impact the comparison.

And finally, there does appear to be a range of moving averages, medium-term to long-term rather than short-term, that provides robust coverage of trend exposure. Isolating the single best lookback, whether that is the 10 month, the 200 day, or the 198 day, is a data-mining exercise that overfits the backtest and leaves the portfolio dependent on one arbitrary horizon. On month end data the blended arrays beat the single 10 month average outright, which is the clearest argument for using an array at all.

## Future Investigation

In a future post, we could could investigate:

* Different combinations of asset classes
* Different moving average lookback periods
* Different weighting schemes for the assets in the portfolio

With the above, we could generate dozens of different portfolio configurations to test and analyze.

## References

1. [A Quantitative Approach to Tactical Asset Allocation](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461)


