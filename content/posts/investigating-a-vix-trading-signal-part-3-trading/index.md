---
title: "Investigating A VIX Trading Signal, Part 3: Trading"
description: A running log of VIX options trades based on the signal from part 2, with positions and profit/loss by volatility period.
summary: A running log of VIX options trades based on the signal from part 2, with positions and profit/loss by volatility period.
slug: investigating-a-vix-trading-signal-part-3-trading
date: 2025-03-03 00:00:01+0000
lastmod: 2026-11-24 00:00:01+0000
feature: tyler-prahm-AWI17F-ocGM-unsplash.jpg
coverCaption: Photo by <a href="https://unsplash.com/@tprahm?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText">Tyler Prahm</a> on <a href="https://unsplash.com/photos/a-close-up-of-a-clock-with-numbers-on-it-AWI17F-ocGM?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText">Unsplash</a>
draft: false
topics: [
    "Pandas", 
    "Python", 
    "Trading",
    "VIX",
    "Yahoo Finance",
]
---

## Introduction

I have recently started trading based on the ideas from [part 2](/posts/investigating-a-vix-trading-signal-part-2-finding-a-signal/), using the following as guidelines:

* Look for opportunities when the VIX is the 7 - 10th deciles to buy puts, opening positions during the VIX spikes and closing them as volatility comes back down
* Look for opportunities when the VIX is in the 1 - 4th deciles to buy calls during periods of lower volatility based on seasonality
* When volatility spikes, sell call spreads and buy puts
* When volatility is low, buy calls
* Open positions with 2, 3, and 4 months to expiration
* Close positions within 4 - 5 weeks of expiration to avoid theta drag

The executed trades, closed positions, and open positions listed below are all automated updates from the transaction history exports from Schwab. The exported CSV files are available in the GitHub repository.

## Python Imports


```python
import pandas as pd
import sys
import warnings

warnings.filterwarnings("ignore")

from datetime import datetime, timedelta
from IPython.display import display
from pathlib import Path

src_directory = str(Path.cwd().parents[2] / "src")
if src_directory not in sys.path:
    sys.path.append(src_directory)

from settings import config

DATA_DIR = config("DATA_DIR")
DATA_MANUAL_DIR = config("DATA_MANUAL_DIR")
SOURCE_DIR = config("SOURCE_DIR")
```

## Python Functions

Here are the functions needed for this project:

* [calc_vix_trade_pnl](/posts/reusable-extensible-python-functions-financial-data-analysis/#calc_vix_trade_pnl): Calculates the profit/loss from VIX options trades.
* [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
* [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
* [plot_vix_with_trades](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_vix_with_trades): Plot the VIX daily high and low prices, along with the VIX spikes, and trades.
* [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.


```python
from calc_vix_trade_pnl import calc_vix_trade_pnl
from load_data import load_data
from pandas_set_decimal_places import pandas_set_decimal_places
from plot_vix_with_trades import plot_vix_with_trades
from yf_pull_data import yf_pull_data
```

## Load Data

The trade plots below show the VIX levels and the spikes (signals) from [part 2](/posts/investigating-a-vix-trading-signal-part-2-finding-a-signal/), so we'll start by loading the VIX data and computing the spike level based on the 10 day SMA of the daily high:


```python
# Set decimal places
pandas_set_decimal_places(2)

# Display all rows of the trade tables
pd.set_option("display.max_rows", None)

yf_pull_data(
    base_directory=DATA_DIR,
    ticker="^VIX",
    adjusted=True,
    source="Yahoo_Finance",
    asset_class="Indices",
    excel_export=True,
    pickle_export=True,
    output_confirmation=True,
)

vix = load_data(
    base_directory=DATA_DIR,
    ticker="^VIX",
    source="Yahoo_Finance",
    asset_class="Indices",
    timeframe="day",
    file_format="excel",
)

# Set 'Date' column as datetime
vix["Date"] = pd.to_datetime(vix["Date"])

# Drop 'Volume'
vix = vix.drop(columns={"Volume"})

# Set Date as index
vix = vix.set_index("Date")

# Forward fill to clean up missing data
vix["High"] = vix["High"].ffill()

# Define the spike multiplier for detecting significant spikes
spike_level = 1.25

# Calculate the spike level based on the shifted 10-period SMA of 'High' and spike multiplier
vix["High_SMA_10"] = vix["High"].rolling(window=10).mean()
vix["High_SMA_10_Shift"] = vix["High_SMA_10"].shift(1)
vix["Spike_Level_SMA"] = vix["High_SMA_10_Shift"] * spike_level

# Determine if 'High' exceeds the spike level (indicates a spike)
vix["Spike_SMA"] = vix["High"] >= vix["Spike_Level_SMA"]
```

    The first and last date of data for ^VIX is: 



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
      <th>Close</th>
      <th>High</th>
      <th>Low</th>
      <th>Open</th>
      <th>Volume</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>1990-01-02</th>
      <td>17.24</td>
      <td>17.24</td>
      <td>17.24</td>
      <td>17.24</td>
      <td>0</td>
    </tr>
  </tbody>
</table>
</div>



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
      <th>Close</th>
      <th>High</th>
      <th>Low</th>
      <th>Open</th>
      <th>Volume</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2026-12-10</th>
      <td>26.23</td>
      <td>26.53</td>
      <td>19.89</td>
      <td>21.70</td>
      <td>0</td>
    </tr>
  </tbody>
</table>
</div>


    Yahoo Finance data complete for ^VIX
    --------------------


## Trading History

### Trades Executed

Here are the trades executed to date, with any comments related to execution, market sentiment, reason for opening/closing position, VIX level, etc.


```python
# Import CSV file of VIX transactions from IRA and Brokerage accounts
vix_transactions_IRA = pd.read_csv(DATA_MANUAL_DIR / "VIX_Transactions_IRA.csv")
vix_transactions_Brokerage = pd.read_excel(
    DATA_MANUAL_DIR / "VIX_Transactions_Brokerage.xlsx",
    sheet_name="VIX_Transactions_Brokerage",
)

# Combine the two DataFrames
vix_transactions = pd.concat(
    [vix_transactions_IRA, vix_transactions_Brokerage], ignore_index=True
)

# Drop unnecessary columns
vix_transactions = vix_transactions.drop(columns={"Description"})

# Convert Amount, Price, and Fees & Comm columns to numeric
vix_transactions["Amount"] = (
    vix_transactions["Amount"].replace({r"\$": "", ",": ""}, regex=True).astype(float)
)
vix_transactions["Price"] = (
    vix_transactions["Price"].replace({r"\$": "", ",": ""}, regex=True).astype(float)
)
vix_transactions["Fees & Comm"] = (
    vix_transactions["Fees & Comm"]
    .replace({r"\$": "", ",": ""}, regex=True)
    .astype(float)
)

# Convert Amount column to absolute values
vix_transactions["Amount"] = abs(vix_transactions["Amount"])

# Extract date for option expiration with regex (MM/DD/YYYY)
vix_transactions["Exp_Date"] = vix_transactions["Symbol"].str.extract(
    r"(\d{2}/\d{2}/\d{4})"
)

# Extract date for option strike price with regex and convert to float
vix_transactions["Strike_Price"] = (
    vix_transactions["Symbol"].str.extract(r"(\d{2}\.\d{2})").astype(float)
)

# Convert expiration date and trade date to datetime
vix_transactions["Exp_Date"] = pd.to_datetime(
    vix_transactions["Exp_Date"], format="%m/%d/%Y"
)
vix_transactions["Date"] = pd.to_datetime(vix_transactions["Date"])

# Rename date to trade date
vix_transactions = vix_transactions.rename(columns={"Date": "Trade_Date"})

# Sort by Exp_Date, then Strike_Price, then Trade_Date
vix_transactions = vix_transactions.sort_values(
    by=["Exp_Date", "Strike_Price", "Trade_Date"],
    ascending=[True, True, True],
)

# Reset index
vix_transactions = vix_transactions.reset_index(drop=True)

# Calculate calendar days from trade date to expiration, placed after Symbol
vix_transactions.insert(
    loc=vix_transactions.columns.get_loc("Symbol") + 1,
    column="Days_To_Exp",
    value=(vix_transactions["Exp_Date"] - vix_transactions["Trade_Date"]).dt.days,
)

display(vix_transactions.drop(columns=["Exp_Date", "Strike_Price"]))
```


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
      <th>Trade_Date</th>
      <th>Action</th>
      <th>Symbol</th>
      <th>Days_To_Exp</th>
      <th>Quantity</th>
      <th>Price</th>
      <th>Fees &amp; Comm</th>
      <th>Amount</th>
      <th>Approx_VIX_Level</th>
      <th>Comments</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>2024-08-05</td>
      <td>Buy to Open</td>
      <td>VIX 09/18/2024 34.00 P</td>
      <td>44</td>
      <td>1</td>
      <td>10.95</td>
      <td>1.08</td>
      <td>1096.08</td>
      <td>34.33</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>1</th>
      <td>2024-08-21</td>
      <td>Sell to Close</td>
      <td>VIX 09/18/2024 34.00 P</td>
      <td>28</td>
      <td>1</td>
      <td>17.95</td>
      <td>1.08</td>
      <td>1793.92</td>
      <td>16.50</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>2</th>
      <td>2024-08-05</td>
      <td>Buy to Open</td>
      <td>VIX 10/16/2024 40.00 P</td>
      <td>72</td>
      <td>1</td>
      <td>16.35</td>
      <td>1.08</td>
      <td>1636.08</td>
      <td>42.71</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>3</th>
      <td>2024-09-18</td>
      <td>Sell to Close</td>
      <td>VIX 10/16/2024 40.00 P</td>
      <td>28</td>
      <td>1</td>
      <td>21.54</td>
      <td>1.08</td>
      <td>2152.92</td>
      <td>18.85</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>4</th>
      <td>2024-08-07</td>
      <td>Buy to Open</td>
      <td>VIX 11/20/2024 25.00 P</td>
      <td>105</td>
      <td>2</td>
      <td>5.90</td>
      <td>2.16</td>
      <td>1182.16</td>
      <td>27.11</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>5</th>
      <td>2024-11-04</td>
      <td>Sell to Close</td>
      <td>VIX 11/20/2024 25.00 P</td>
      <td>16</td>
      <td>2</td>
      <td>6.10</td>
      <td>2.16</td>
      <td>1217.84</td>
      <td>22.43</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>6</th>
      <td>2024-08-06</td>
      <td>Buy to Open</td>
      <td>VIX 12/18/2024 30.00 P</td>
      <td>134</td>
      <td>1</td>
      <td>10.25</td>
      <td>1.08</td>
      <td>1026.08</td>
      <td>32.27</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>7</th>
      <td>2024-11-27</td>
      <td>Sell to Close</td>
      <td>VIX 12/18/2024 30.00 P</td>
      <td>21</td>
      <td>1</td>
      <td>14.95</td>
      <td>1.08</td>
      <td>1493.92</td>
      <td>14.04</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>8</th>
      <td>2025-03-04</td>
      <td>Buy to Open</td>
      <td>VIX 04/16/2025 25.00 P</td>
      <td>43</td>
      <td>5</td>
      <td>5.65</td>
      <td>5.40</td>
      <td>2830.40</td>
      <td>25.75</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>9</th>
      <td>2025-03-24</td>
      <td>Sell to Close</td>
      <td>VIX 04/16/2025 25.00 P</td>
      <td>23</td>
      <td>5</td>
      <td>7.00</td>
      <td>5.40</td>
      <td>3494.60</td>
      <td>18.01</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>10</th>
      <td>2025-03-10</td>
      <td>Buy to Open</td>
      <td>VIX 05/21/2025 26.00 P</td>
      <td>72</td>
      <td>5</td>
      <td>7.10</td>
      <td>5.40</td>
      <td>3555.40</td>
      <td>27.54</td>
      <td>Missed opportunity to close position for 20% p...</td>
    </tr>
    <tr>
      <th>11</th>
      <td>2025-04-04</td>
      <td>Buy to Open</td>
      <td>VIX 05/21/2025 26.00 P</td>
      <td>47</td>
      <td>10</td>
      <td>4.10</td>
      <td>10.81</td>
      <td>4110.81</td>
      <td>38.88</td>
      <td>Averaged down on existing position</td>
    </tr>
    <tr>
      <th>12</th>
      <td>2025-04-24</td>
      <td>Sell to Close</td>
      <td>VIX 05/21/2025 26.00 P</td>
      <td>27</td>
      <td>7</td>
      <td>3.50</td>
      <td>7.57</td>
      <td>2442.43</td>
      <td>27.37</td>
      <td>Sold half of position due to vol spike concern...</td>
    </tr>
    <tr>
      <th>13</th>
      <td>2025-05-02</td>
      <td>Sell to Close</td>
      <td>VIX 05/21/2025 26.00 P</td>
      <td>19</td>
      <td>4</td>
      <td>4.35</td>
      <td>4.32</td>
      <td>1735.68</td>
      <td>22.73</td>
      <td>Sold half of remaining position due to vol spi...</td>
    </tr>
    <tr>
      <th>14</th>
      <td>2025-05-07</td>
      <td>Sell to Close</td>
      <td>VIX 05/21/2025 26.00 P</td>
      <td>14</td>
      <td>4</td>
      <td>3.55</td>
      <td>4.32</td>
      <td>1415.68</td>
      <td>24.49</td>
      <td>Closed position ahead of Fed’s (Powell’s) comm...</td>
    </tr>
    <tr>
      <th>15</th>
      <td>2025-04-04</td>
      <td>Buy to Open</td>
      <td>VIX 05/21/2025 37.00 P</td>
      <td>47</td>
      <td>3</td>
      <td>13.20</td>
      <td>3.24</td>
      <td>3963.24</td>
      <td>36.46</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>16</th>
      <td>2025-05-07</td>
      <td>Sell to Close</td>
      <td>VIX 05/21/2025 37.00 P</td>
      <td>14</td>
      <td>3</td>
      <td>13.75</td>
      <td>3.24</td>
      <td>4121.76</td>
      <td>24.51</td>
      <td>Closed position ahead of Fed’s (Powell’s) comm...</td>
    </tr>
    <tr>
      <th>17</th>
      <td>2025-04-08</td>
      <td>Buy to Open</td>
      <td>VIX 05/21/2025 50.00 P</td>
      <td>43</td>
      <td>2</td>
      <td>21.15</td>
      <td>2.16</td>
      <td>4232.16</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>18</th>
      <td>2025-04-24</td>
      <td>Sell to Close</td>
      <td>VIX 05/21/2025 50.00 P</td>
      <td>27</td>
      <td>1</td>
      <td>25.30</td>
      <td>1.08</td>
      <td>2528.92</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>19</th>
      <td>2025-04-25</td>
      <td>Sell to Close</td>
      <td>VIX 05/21/2025 50.00 P</td>
      <td>26</td>
      <td>1</td>
      <td>25.65</td>
      <td>1.08</td>
      <td>2563.92</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>20</th>
      <td>2025-04-03</td>
      <td>Buy to Open</td>
      <td>VIX 06/18/2025 27.00 P</td>
      <td>76</td>
      <td>8</td>
      <td>7.05</td>
      <td>8.65</td>
      <td>5648.65</td>
      <td>27.62</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>21</th>
      <td>2025-04-08</td>
      <td>Buy to Open</td>
      <td>VIX 06/18/2025 27.00 P</td>
      <td>71</td>
      <td>4</td>
      <td>4.55</td>
      <td>4.32</td>
      <td>1824.32</td>
      <td>55.44</td>
      <td>Averaged down on existing position</td>
    </tr>
    <tr>
      <th>22</th>
      <td>2025-05-12</td>
      <td>Sell to Close</td>
      <td>VIX 06/18/2025 27.00 P</td>
      <td>37</td>
      <td>6</td>
      <td>7.55</td>
      <td>6.49</td>
      <td>4523.51</td>
      <td>19.05</td>
      <td>Market up on positive news of lowering tariffs...</td>
    </tr>
    <tr>
      <th>23</th>
      <td>2025-05-12</td>
      <td>Sell to Close</td>
      <td>VIX 06/18/2025 27.00 P</td>
      <td>37</td>
      <td>6</td>
      <td>7.40</td>
      <td>6.49</td>
      <td>4433.51</td>
      <td>19.47</td>
      <td>Market up on positive news of lowering tariffs...</td>
    </tr>
    <tr>
      <th>24</th>
      <td>2025-04-04</td>
      <td>Buy to Open</td>
      <td>VIX 06/18/2025 36.00 P</td>
      <td>75</td>
      <td>3</td>
      <td>13.40</td>
      <td>3.24</td>
      <td>4023.24</td>
      <td>36.61</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>25</th>
      <td>2025-05-12</td>
      <td>Sell to Close</td>
      <td>VIX 06/18/2025 36.00 P</td>
      <td>37</td>
      <td>3</td>
      <td>16.00</td>
      <td>3.24</td>
      <td>4796.76</td>
      <td>19.14</td>
      <td>Market up on positive news of lowering tariffs...</td>
    </tr>
    <tr>
      <th>26</th>
      <td>2025-04-07</td>
      <td>Buy to Open</td>
      <td>VIX 06/18/2025 45.00 P</td>
      <td>72</td>
      <td>2</td>
      <td>18.85</td>
      <td>2.16</td>
      <td>3772.16</td>
      <td>53.65</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>27</th>
      <td>2025-05-12</td>
      <td>Sell to Close</td>
      <td>VIX 06/18/2025 45.00 P</td>
      <td>37</td>
      <td>2</td>
      <td>25.00</td>
      <td>2.16</td>
      <td>4997.84</td>
      <td>19.24</td>
      <td>Market up on positive news of lowering tariffs...</td>
    </tr>
    <tr>
      <th>28</th>
      <td>2025-04-03</td>
      <td>Buy to Open</td>
      <td>VIX 07/16/2025 29.00 P</td>
      <td>104</td>
      <td>5</td>
      <td>8.55</td>
      <td>5.40</td>
      <td>4280.40</td>
      <td>29.03</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>29</th>
      <td>2025-05-13</td>
      <td>Sell to Close</td>
      <td>VIX 07/16/2025 29.00 P</td>
      <td>64</td>
      <td>3</td>
      <td>10.40</td>
      <td>3.24</td>
      <td>3116.76</td>
      <td>17.72</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>30</th>
      <td>2025-05-13</td>
      <td>Sell to Close</td>
      <td>VIX 07/16/2025 29.00 P</td>
      <td>64</td>
      <td>2</td>
      <td>10.30</td>
      <td>2.16</td>
      <td>2057.84</td>
      <td>17.68</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>31</th>
      <td>2025-04-04</td>
      <td>Buy to Open</td>
      <td>VIX 07/16/2025 36.00 P</td>
      <td>103</td>
      <td>3</td>
      <td>13.80</td>
      <td>3.24</td>
      <td>4143.24</td>
      <td>36.95</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>32</th>
      <td>2025-05-13</td>
      <td>Sell to Close</td>
      <td>VIX 07/16/2025 36.00 P</td>
      <td>64</td>
      <td>1</td>
      <td>17.00</td>
      <td>1.08</td>
      <td>1698.92</td>
      <td>17.79</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>33</th>
      <td>2025-05-13</td>
      <td>Sell to Close</td>
      <td>VIX 07/16/2025 36.00 P</td>
      <td>64</td>
      <td>2</td>
      <td>16.90</td>
      <td>2.16</td>
      <td>3377.84</td>
      <td>17.72</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>34</th>
      <td>2025-04-07</td>
      <td>Buy to Open</td>
      <td>VIX 07/16/2025 45.00 P</td>
      <td>100</td>
      <td>2</td>
      <td>21.55</td>
      <td>2.16</td>
      <td>4312.16</td>
      <td>46.17</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>35</th>
      <td>2025-05-13</td>
      <td>Sell to Close</td>
      <td>VIX 07/16/2025 45.00 P</td>
      <td>64</td>
      <td>2</td>
      <td>25.65</td>
      <td>2.16</td>
      <td>5127.84</td>
      <td>17.96</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>36</th>
      <td>2025-04-07</td>
      <td>Buy to Open</td>
      <td>VIX 08/20/2025 45.00 P</td>
      <td>135</td>
      <td>2</td>
      <td>21.75</td>
      <td>2.16</td>
      <td>4352.16</td>
      <td>49.07</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>37</th>
      <td>2025-05-13</td>
      <td>Sell to Close</td>
      <td>VIX 08/20/2025 45.00 P</td>
      <td>99</td>
      <td>2</td>
      <td>25.40</td>
      <td>2.16</td>
      <td>5077.84</td>
      <td>18.06</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>38</th>
      <td>2025-06-26</td>
      <td>Buy to Open</td>
      <td>VIX 09/17/2025 20.00 C</td>
      <td>83</td>
      <td>10</td>
      <td>3.00</td>
      <td>10.81</td>
      <td>3010.81</td>
      <td>16.37</td>
      <td>Opened long dated call position; VIX level at ...</td>
    </tr>
    <tr>
      <th>39</th>
      <td>2025-08-01</td>
      <td>Sell to Close</td>
      <td>VIX 09/17/2025 20.00 C</td>
      <td>47</td>
      <td>5</td>
      <td>3.05</td>
      <td>5.40</td>
      <td>1519.60</td>
      <td>20.48</td>
      <td>Sold half of position due to theta drag, held ...</td>
    </tr>
    <tr>
      <th>40</th>
      <td>2025-08-12</td>
      <td>Buy to Open</td>
      <td>VIX 09/17/2025 20.00 C</td>
      <td>36</td>
      <td>10</td>
      <td>1.54</td>
      <td>9.31</td>
      <td>1549.31</td>
      <td>14.87</td>
      <td>Doubled existing position to reduce cost basis</td>
    </tr>
    <tr>
      <th>41</th>
      <td>2025-08-22</td>
      <td>Buy to Open</td>
      <td>VIX 09/17/2025 20.00 C</td>
      <td>26</td>
      <td>15</td>
      <td>0.88</td>
      <td>12.01</td>
      <td>1332.01</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>42</th>
      <td>2025-08-29</td>
      <td>Sell to Close</td>
      <td>VIX 09/17/2025 20.00 C</td>
      <td>19</td>
      <td>15</td>
      <td>0.80</td>
      <td>12.01</td>
      <td>1187.99</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>43</th>
      <td>2025-09-02</td>
      <td>Sell to Close</td>
      <td>VIX 09/17/2025 20.00 C</td>
      <td>15</td>
      <td>15</td>
      <td>1.33</td>
      <td>13.96</td>
      <td>1981.04</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>44</th>
      <td>2025-08-12</td>
      <td>Buy to Open</td>
      <td>VIX 10/22/2025 19.00 C</td>
      <td>71</td>
      <td>10</td>
      <td>3.05</td>
      <td>10.81</td>
      <td>3060.81</td>
      <td>15.22</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>45</th>
      <td>2025-09-29</td>
      <td>Sell to Close</td>
      <td>VIX 10/22/2025 19.00 C</td>
      <td>23</td>
      <td>10</td>
      <td>1.20</td>
      <td>9.31</td>
      <td>1190.69</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>46</th>
      <td>2025-08-22</td>
      <td>Buy to Open</td>
      <td>VIX 10/22/2025 20.00 C</td>
      <td>61</td>
      <td>10</td>
      <td>2.12</td>
      <td>10.81</td>
      <td>2130.81</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>47</th>
      <td>2025-09-02</td>
      <td>Sell to Close</td>
      <td>VIX 10/22/2025 20.00 C</td>
      <td>50</td>
      <td>10</td>
      <td>2.65</td>
      <td>10.81</td>
      <td>2639.19</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>48</th>
      <td>2025-07-23</td>
      <td>Buy to Open</td>
      <td>VIX 10/22/2025 21.00 C</td>
      <td>91</td>
      <td>10</td>
      <td>2.92</td>
      <td>10.81</td>
      <td>2930.81</td>
      <td>15.40</td>
      <td>Continued low volatility, opened long dated ca...</td>
    </tr>
    <tr>
      <th>49</th>
      <td>2025-09-29</td>
      <td>Sell to Close</td>
      <td>VIX 10/22/2025 21.00 C</td>
      <td>23</td>
      <td>10</td>
      <td>0.91</td>
      <td>8.01</td>
      <td>901.99</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>50</th>
      <td>2025-06-26</td>
      <td>Buy to Open</td>
      <td>VIX 10/22/2025 22.00 C</td>
      <td>118</td>
      <td>10</td>
      <td>2.94</td>
      <td>10.81</td>
      <td>2950.81</td>
      <td>16.43</td>
      <td>Opened long dated call position; VIX level at ...</td>
    </tr>
    <tr>
      <th>51</th>
      <td>2025-09-15</td>
      <td>Sell to Close</td>
      <td>VIX 10/22/2025 22.00 C</td>
      <td>37</td>
      <td>10</td>
      <td>1.08</td>
      <td>9.31</td>
      <td>1070.69</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>52</th>
      <td>2025-07-17</td>
      <td>Buy to Open</td>
      <td>VIX 10/22/2025 23.00 C</td>
      <td>97</td>
      <td>10</td>
      <td>2.75</td>
      <td>10.81</td>
      <td>2760.81</td>
      <td>16.86</td>
      <td>Continued low volatility, opened long dated ca...</td>
    </tr>
    <tr>
      <th>53</th>
      <td>2025-09-15</td>
      <td>Sell to Close</td>
      <td>VIX 10/22/2025 23.00 C</td>
      <td>37</td>
      <td>10</td>
      <td>0.98</td>
      <td>8.01</td>
      <td>971.99</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>54</th>
      <td>2025-09-29</td>
      <td>Buy to Open</td>
      <td>VIX 11/19/2025 16.00 C</td>
      <td>51</td>
      <td>10</td>
      <td>3.65</td>
      <td>10.81</td>
      <td>3660.81</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>55</th>
      <td>2025-10-10</td>
      <td>Sell to Close</td>
      <td>VIX 11/19/2025 16.00 C</td>
      <td>40</td>
      <td>10</td>
      <td>4.80</td>
      <td>10.81</td>
      <td>4789.19</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>56</th>
      <td>2025-08-22</td>
      <td>Buy to Open</td>
      <td>VIX 11/19/2025 19.00 C</td>
      <td>89</td>
      <td>10</td>
      <td>3.17</td>
      <td>10.81</td>
      <td>3180.81</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>57</th>
      <td>2025-09-02</td>
      <td>Sell to Close</td>
      <td>VIX 11/19/2025 19.00 C</td>
      <td>78</td>
      <td>10</td>
      <td>3.70</td>
      <td>10.81</td>
      <td>3689.19</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>58</th>
      <td>2025-08-13</td>
      <td>Buy to Open</td>
      <td>VIX 11/19/2025 20.00 C</td>
      <td>98</td>
      <td>10</td>
      <td>3.26</td>
      <td>10.81</td>
      <td>3270.81</td>
      <td>14.56</td>
      <td>VIX at ~0 decile based on the YTD VIX data</td>
    </tr>
    <tr>
      <th>59</th>
      <td>2025-10-09</td>
      <td>Sell to Close</td>
      <td>VIX 11/19/2025 20.00 C</td>
      <td>41</td>
      <td>10</td>
      <td>2.08</td>
      <td>10.81</td>
      <td>2069.19</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>60</th>
      <td>2025-08-12</td>
      <td>Buy to Open</td>
      <td>VIX 11/19/2025 21.00 C</td>
      <td>99</td>
      <td>10</td>
      <td>3.00</td>
      <td>10.81</td>
      <td>3010.81</td>
      <td>15.17</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>61</th>
      <td>2025-10-08</td>
      <td>Sell to Close</td>
      <td>VIX 11/19/2025 21.00 C</td>
      <td>42</td>
      <td>10</td>
      <td>1.83</td>
      <td>9.31</td>
      <td>1820.69</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>62</th>
      <td>2025-09-11</td>
      <td>Buy to Open</td>
      <td>VIX 12/17/2025 17.00 C</td>
      <td>97</td>
      <td>10</td>
      <td>3.90</td>
      <td>10.81</td>
      <td>3910.81</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>63</th>
      <td>2025-10-10</td>
      <td>Sell to Close</td>
      <td>VIX 12/17/2025 17.00 C</td>
      <td>68</td>
      <td>10</td>
      <td>4.60</td>
      <td>10.81</td>
      <td>4589.19</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>64</th>
      <td>2025-12-19</td>
      <td>Buy to Open</td>
      <td>VIX 02/18/2026 22.00 C</td>
      <td>61</td>
      <td>10</td>
      <td>1.69</td>
      <td>9.31</td>
      <td>1699.31</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>65</th>
      <td>2026-01-20</td>
      <td>Sell to Close</td>
      <td>VIX 02/18/2026 22.00 C</td>
      <td>29</td>
      <td>10</td>
      <td>1.74</td>
      <td>9.31</td>
      <td>1730.69</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>66</th>
      <td>2026-03-27</td>
      <td>Buy to Open</td>
      <td>VIX 06/17/2026 22.00 P</td>
      <td>82</td>
      <td>10</td>
      <td>2.41</td>
      <td>10.82</td>
      <td>2420.82</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>67</th>
      <td>2026-04-10</td>
      <td>Sell to Close</td>
      <td>VIX 06/17/2026 22.00 P</td>
      <td>68</td>
      <td>10</td>
      <td>3.30</td>
      <td>10.82</td>
      <td>3289.18</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>68</th>
      <td>2026-11-05</td>
      <td>Buy to Open</td>
      <td>VIX 02/17/2027 20.00 P</td>
      <td>104</td>
      <td>10</td>
      <td>2.54</td>
      <td>10.81</td>
      <td>2550.81</td>
      <td>24.18</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>69</th>
      <td>2026-11-12</td>
      <td>Sell to Close</td>
      <td>VIX 02/17/2027 20.00 P</td>
      <td>97</td>
      <td>10</td>
      <td>2.83</td>
      <td>10.81</td>
      <td>2819.19</td>
      <td>18.38</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>70</th>
      <td>2026-11-20</td>
      <td>Buy to Open</td>
      <td>VIX 02/17/2027 23.00 P</td>
      <td>89</td>
      <td>5</td>
      <td>2.83</td>
      <td>5.41</td>
      <td>1420.41</td>
      <td>37.64</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>71</th>
      <td>2026-12-01</td>
      <td>Sell to Close</td>
      <td>VIX 02/17/2027 23.00 P</td>
      <td>78</td>
      <td>5</td>
      <td>4.10</td>
      <td>5.41</td>
      <td>2044.59</td>
      <td>19.58</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>72</th>
      <td>2026-11-05</td>
      <td>Buy to Open</td>
      <td>VIX 03/17/2027 20.00 P</td>
      <td>132</td>
      <td>5</td>
      <td>2.71</td>
      <td>5.41</td>
      <td>1360.41</td>
      <td>24.18</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>73</th>
      <td>2026-11-20</td>
      <td>Buy to Open</td>
      <td>VIX 03/17/2027 22.00 P</td>
      <td>117</td>
      <td>5</td>
      <td>2.91</td>
      <td>5.41</td>
      <td>1460.41</td>
      <td>28.45</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>74</th>
      <td>2026-11-20</td>
      <td>Buy to Open</td>
      <td>VIX 03/17/2027 23.00 P</td>
      <td>117</td>
      <td>5</td>
      <td>3.22</td>
      <td>5.41</td>
      <td>1615.41</td>
      <td>37.64</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>75</th>
      <td>2026-11-05</td>
      <td>Buy to Open</td>
      <td>VIX 04/21/2027 20.00 P</td>
      <td>167</td>
      <td>5</td>
      <td>2.79</td>
      <td>5.41</td>
      <td>1400.41</td>
      <td>24.18</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>76</th>
      <td>2026-11-20</td>
      <td>Buy to Open</td>
      <td>VIX 04/21/2027 22.00 P</td>
      <td>152</td>
      <td>5</td>
      <td>3.00</td>
      <td>5.41</td>
      <td>1505.41</td>
      <td>28.56</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>


Each of the periods below uses the following function, which calculates the closed and open positions and the profit/loss for the trades within a range of expiration dates and trade dates, and then plots the trades along with the VIX levels:


```python
def trade_period(
    exp_start_date,
    exp_end_date,
    trade_start_date,
    trade_end_date,
    x_tick_spacing,
    y_tick_spacing,
):
    (
        trades,
        closed_pos,
        open_pos,
        per_pnl,
        pnl,
        tot_opened_pos_mkt_val,
        tot_closed_pos_mkt_val,
    ) = calc_vix_trade_pnl(
        transaction_df=vix_transactions,
        exp_start_date=exp_start_date,
        exp_end_date=exp_end_date,
        trade_start_date=trade_start_date,
        trade_end_date=trade_end_date,
    )

    # Extend the plot 10 days before and after the trade dates
    plot_start = datetime.strptime(trade_start_date, "%Y-%m-%d") - timedelta(days=10)
    plot_end = datetime.strptime(trade_end_date, "%Y-%m-%d") + timedelta(days=10)

    plot_vix_with_trades(
        vix_price_df=vix,
        trades_df=trades,
        plot_start_date=plot_start.strftime("%Y-%m-%d"),
        plot_end_date=plot_end.strftime("%Y-%m-%d"),
        x_tick_spacing=x_tick_spacing,
        y_tick_spacing=y_tick_spacing,
        index_number=None,
        export_plot=False,
    )

    return (
        closed_pos,
        open_pos,
        per_pnl,
        pnl,
        tot_opened_pos_mkt_val,
        tot_closed_pos_mkt_val,
    )


def print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val):
    print(f"Total Opened Position Market Value: {tot_opened_pos_mkt_val}")
    print(f"Total Closed Position Market Value: {tot_closed_pos_mkt_val}")
    print(f"Net Profit/Loss: {pnl}")
    print(f"Percent Profit/Loss: {per_pnl}")
```

#### Volatility In August 2024

Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:


```python
closed_pos, open_pos, per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val = (
    trade_period(
        exp_start_date="2024-09-18",
        exp_end_date="2024-12-18",
        trade_start_date="2024-08-05",
        trade_end_date="2024-11-27",
        x_tick_spacing=10,
        y_tick_spacing=5,
    )
)
```


    
![png](investigating-a-vix-trading-signal-part-3-trading_files/investigating-a-vix-trading-signal-part-3-trading_18_0.png)
    


Closed positions:


```python
display(closed_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Amount_Sell</th>
      <th>Quantity_Sell</th>
      <th>Days_To_Exp_Sell</th>
      <th>Realized_PnL</th>
      <th>Percent_PnL</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 09/18/2024 34.00 P</td>
      <td>1096.08</td>
      <td>1</td>
      <td>44</td>
      <td>1793.92</td>
      <td>1</td>
      <td>28</td>
      <td>697.84</td>
      <td>0.64</td>
    </tr>
    <tr>
      <th>1</th>
      <td>VIX 10/16/2024 40.00 P</td>
      <td>1636.08</td>
      <td>1</td>
      <td>72</td>
      <td>2152.92</td>
      <td>1</td>
      <td>28</td>
      <td>516.84</td>
      <td>0.32</td>
    </tr>
    <tr>
      <th>2</th>
      <td>VIX 11/20/2024 25.00 P</td>
      <td>1182.16</td>
      <td>2</td>
      <td>105</td>
      <td>1217.84</td>
      <td>2</td>
      <td>16</td>
      <td>35.68</td>
      <td>0.03</td>
    </tr>
    <tr>
      <th>3</th>
      <td>VIX 12/18/2024 30.00 P</td>
      <td>1026.08</td>
      <td>1</td>
      <td>134</td>
      <td>1493.92</td>
      <td>1</td>
      <td>21</td>
      <td>467.84</td>
      <td>0.46</td>
    </tr>
  </tbody>
</table>
</div>


Open positions:


```python
display(open_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Days_To_Exp_Sell</th>
    </tr>
  </thead>
  <tbody>
  </tbody>
</table>
</div>


Profit/loss:


```python
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $4,940.40
    Total Closed Position Market Value: $6,658.60
    Net Profit/Loss: $1,718.20
    Percent Profit/Loss: 34.78%


#### Volatility In March 2025

Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:


```python
closed_pos, open_pos, per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val = (
    trade_period(
        exp_start_date="2025-04-16",
        exp_end_date="2025-04-16",
        trade_start_date="2025-03-04",
        trade_end_date="2025-03-24",
        x_tick_spacing=3,
        y_tick_spacing=1,
    )
)
```


    
![png](investigating-a-vix-trading-signal-part-3-trading_files/investigating-a-vix-trading-signal-part-3-trading_27_0.png)
    


Closed positions:


```python
display(closed_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Amount_Sell</th>
      <th>Quantity_Sell</th>
      <th>Days_To_Exp_Sell</th>
      <th>Realized_PnL</th>
      <th>Percent_PnL</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 04/16/2025 25.00 P</td>
      <td>2830.40</td>
      <td>5</td>
      <td>43</td>
      <td>3494.60</td>
      <td>5</td>
      <td>23</td>
      <td>664.20</td>
      <td>0.23</td>
    </tr>
  </tbody>
</table>
</div>


Open positions:


```python
display(open_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Days_To_Exp_Sell</th>
    </tr>
  </thead>
  <tbody>
  </tbody>
</table>
</div>


Profit/loss:


```python
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $2,830.40
    Total Closed Position Market Value: $3,494.60
    Net Profit/Loss: $664.20
    Percent Profit/Loss: 23.47%


#### Volatility In April 2025

Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:


```python
closed_pos, open_pos, per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val = (
    trade_period(
        exp_start_date="2025-05-21",
        exp_end_date="2025-08-20",
        trade_start_date="2025-03-10",
        trade_end_date="2025-05-13",
        x_tick_spacing=7,
        y_tick_spacing=5,
    )
)
```


    
![png](investigating-a-vix-trading-signal-part-3-trading_files/investigating-a-vix-trading-signal-part-3-trading_36_0.png)
    


Closed positions:


```python
display(closed_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Amount_Sell</th>
      <th>Quantity_Sell</th>
      <th>Days_To_Exp_Sell</th>
      <th>Realized_PnL</th>
      <th>Percent_PnL</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 05/21/2025 26.00 P</td>
      <td>7666.21</td>
      <td>15</td>
      <td>55</td>
      <td>5593.79</td>
      <td>15</td>
      <td>21</td>
      <td>-2072.42</td>
      <td>-0.27</td>
    </tr>
    <tr>
      <th>1</th>
      <td>VIX 05/21/2025 37.00 P</td>
      <td>3963.24</td>
      <td>3</td>
      <td>47</td>
      <td>4121.76</td>
      <td>3</td>
      <td>14</td>
      <td>158.52</td>
      <td>0.04</td>
    </tr>
    <tr>
      <th>2</th>
      <td>VIX 05/21/2025 50.00 P</td>
      <td>4232.16</td>
      <td>2</td>
      <td>43</td>
      <td>5092.84</td>
      <td>2</td>
      <td>26</td>
      <td>860.68</td>
      <td>0.20</td>
    </tr>
    <tr>
      <th>3</th>
      <td>VIX 06/18/2025 27.00 P</td>
      <td>7472.97</td>
      <td>12</td>
      <td>74</td>
      <td>8957.02</td>
      <td>12</td>
      <td>37</td>
      <td>1484.05</td>
      <td>0.20</td>
    </tr>
    <tr>
      <th>4</th>
      <td>VIX 06/18/2025 36.00 P</td>
      <td>4023.24</td>
      <td>3</td>
      <td>75</td>
      <td>4796.76</td>
      <td>3</td>
      <td>37</td>
      <td>773.52</td>
      <td>0.19</td>
    </tr>
    <tr>
      <th>5</th>
      <td>VIX 06/18/2025 45.00 P</td>
      <td>3772.16</td>
      <td>2</td>
      <td>72</td>
      <td>4997.84</td>
      <td>2</td>
      <td>37</td>
      <td>1225.68</td>
      <td>0.32</td>
    </tr>
    <tr>
      <th>6</th>
      <td>VIX 07/16/2025 29.00 P</td>
      <td>4280.40</td>
      <td>5</td>
      <td>104</td>
      <td>5174.60</td>
      <td>5</td>
      <td>64</td>
      <td>894.20</td>
      <td>0.21</td>
    </tr>
    <tr>
      <th>7</th>
      <td>VIX 07/16/2025 36.00 P</td>
      <td>4143.24</td>
      <td>3</td>
      <td>103</td>
      <td>5076.76</td>
      <td>3</td>
      <td>64</td>
      <td>933.52</td>
      <td>0.23</td>
    </tr>
    <tr>
      <th>8</th>
      <td>VIX 07/16/2025 45.00 P</td>
      <td>4312.16</td>
      <td>2</td>
      <td>100</td>
      <td>5127.84</td>
      <td>2</td>
      <td>64</td>
      <td>815.68</td>
      <td>0.19</td>
    </tr>
    <tr>
      <th>9</th>
      <td>VIX 08/20/2025 45.00 P</td>
      <td>4352.16</td>
      <td>2</td>
      <td>135</td>
      <td>5077.84</td>
      <td>2</td>
      <td>99</td>
      <td>725.68</td>
      <td>0.17</td>
    </tr>
  </tbody>
</table>
</div>


Open positions:


```python
display(open_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Days_To_Exp_Sell</th>
    </tr>
  </thead>
  <tbody>
  </tbody>
</table>
</div>


Profit/loss:


```python
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $48,217.94
    Total Closed Position Market Value: $54,017.05
    Net Profit/Loss: $5,799.11
    Percent Profit/Loss: 12.03%


#### Low Volatility In June, July, August, September, October, November 2025

Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:


```python
closed_pos, open_pos, per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val = (
    trade_period(
        exp_start_date="2025-09-17",
        exp_end_date="2025-12-31",
        trade_start_date="2025-06-26",
        trade_end_date="2025-11-30",
        x_tick_spacing=10,
        y_tick_spacing=2,
    )
)
```


    
![png](investigating-a-vix-trading-signal-part-3-trading_files/investigating-a-vix-trading-signal-part-3-trading_45_0.png)
    


Closed positions:


```python
display(closed_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Amount_Sell</th>
      <th>Quantity_Sell</th>
      <th>Days_To_Exp_Sell</th>
      <th>Realized_PnL</th>
      <th>Percent_PnL</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 09/17/2025 20.00 C</td>
      <td>5892.13</td>
      <td>35</td>
      <td>45</td>
      <td>4688.63</td>
      <td>35</td>
      <td>21</td>
      <td>-1203.50</td>
      <td>-0.20</td>
    </tr>
    <tr>
      <th>1</th>
      <td>VIX 10/22/2025 19.00 C</td>
      <td>3060.81</td>
      <td>10</td>
      <td>71</td>
      <td>1190.69</td>
      <td>10</td>
      <td>23</td>
      <td>-1870.12</td>
      <td>-0.61</td>
    </tr>
    <tr>
      <th>2</th>
      <td>VIX 10/22/2025 20.00 C</td>
      <td>2130.81</td>
      <td>10</td>
      <td>61</td>
      <td>2639.19</td>
      <td>10</td>
      <td>50</td>
      <td>508.38</td>
      <td>0.24</td>
    </tr>
    <tr>
      <th>3</th>
      <td>VIX 10/22/2025 21.00 C</td>
      <td>2930.81</td>
      <td>10</td>
      <td>91</td>
      <td>901.99</td>
      <td>10</td>
      <td>23</td>
      <td>-2028.82</td>
      <td>-0.69</td>
    </tr>
    <tr>
      <th>4</th>
      <td>VIX 10/22/2025 22.00 C</td>
      <td>2950.81</td>
      <td>10</td>
      <td>118</td>
      <td>1070.69</td>
      <td>10</td>
      <td>37</td>
      <td>-1880.12</td>
      <td>-0.64</td>
    </tr>
    <tr>
      <th>5</th>
      <td>VIX 10/22/2025 23.00 C</td>
      <td>2760.81</td>
      <td>10</td>
      <td>97</td>
      <td>971.99</td>
      <td>10</td>
      <td>37</td>
      <td>-1788.82</td>
      <td>-0.65</td>
    </tr>
    <tr>
      <th>6</th>
      <td>VIX 11/19/2025 16.00 C</td>
      <td>3660.81</td>
      <td>10</td>
      <td>51</td>
      <td>4789.19</td>
      <td>10</td>
      <td>40</td>
      <td>1128.38</td>
      <td>0.31</td>
    </tr>
    <tr>
      <th>7</th>
      <td>VIX 11/19/2025 19.00 C</td>
      <td>3180.81</td>
      <td>10</td>
      <td>89</td>
      <td>3689.19</td>
      <td>10</td>
      <td>78</td>
      <td>508.38</td>
      <td>0.16</td>
    </tr>
    <tr>
      <th>8</th>
      <td>VIX 11/19/2025 20.00 C</td>
      <td>3270.81</td>
      <td>10</td>
      <td>98</td>
      <td>2069.19</td>
      <td>10</td>
      <td>41</td>
      <td>-1201.62</td>
      <td>-0.37</td>
    </tr>
    <tr>
      <th>9</th>
      <td>VIX 11/19/2025 21.00 C</td>
      <td>3010.81</td>
      <td>10</td>
      <td>99</td>
      <td>1820.69</td>
      <td>10</td>
      <td>42</td>
      <td>-1190.12</td>
      <td>-0.40</td>
    </tr>
    <tr>
      <th>10</th>
      <td>VIX 12/17/2025 17.00 C</td>
      <td>3910.81</td>
      <td>10</td>
      <td>97</td>
      <td>4589.19</td>
      <td>10</td>
      <td>68</td>
      <td>678.38</td>
      <td>0.17</td>
    </tr>
  </tbody>
</table>
</div>


Open positions:


```python
display(open_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Days_To_Exp_Sell</th>
    </tr>
  </thead>
  <tbody>
  </tbody>
</table>
</div>


Profit/loss:


```python
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $36,760.23
    Total Closed Position Market Value: $28,420.63
    Net Profit/Loss: $-8,339.60
    Percent Profit/Loss: -22.69%


#### Low Volatility In December 2025

Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:


```python
closed_pos, open_pos, per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val = (
    trade_period(
        exp_start_date="2026-01-31",
        exp_end_date="2026-02-28",
        trade_start_date="2025-12-01",
        trade_end_date="2026-01-31",
        x_tick_spacing=5,
        y_tick_spacing=1,
    )
)
```


    
![png](investigating-a-vix-trading-signal-part-3-trading_files/investigating-a-vix-trading-signal-part-3-trading_54_0.png)
    


Closed positions:


```python
display(closed_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Amount_Sell</th>
      <th>Quantity_Sell</th>
      <th>Days_To_Exp_Sell</th>
      <th>Realized_PnL</th>
      <th>Percent_PnL</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 02/18/2026 22.00 C</td>
      <td>1699.31</td>
      <td>10</td>
      <td>61</td>
      <td>1730.69</td>
      <td>10</td>
      <td>29</td>
      <td>31.38</td>
      <td>0.02</td>
    </tr>
  </tbody>
</table>
</div>


Open positions:


```python
display(open_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Days_To_Exp_Sell</th>
    </tr>
  </thead>
  <tbody>
  </tbody>
</table>
</div>


Profit/loss:


```python
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $1,699.31
    Total Closed Position Market Value: $1,730.69
    Net Profit/Loss: $31.38
    Percent Profit/Loss: 1.85%


#### Volatility In March, April 2026

Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:


```python
closed_pos, open_pos, per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val = (
    trade_period(
        exp_start_date="2026-06-01",
        exp_end_date="2026-06-30",
        trade_start_date="2026-03-01",
        trade_end_date="2026-04-30",
        x_tick_spacing=5,
        y_tick_spacing=2,
    )
)
```


    
![png](investigating-a-vix-trading-signal-part-3-trading_files/investigating-a-vix-trading-signal-part-3-trading_63_0.png)
    


Closed positions:


```python
display(closed_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Amount_Sell</th>
      <th>Quantity_Sell</th>
      <th>Days_To_Exp_Sell</th>
      <th>Realized_PnL</th>
      <th>Percent_PnL</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 06/17/2026 22.00 P</td>
      <td>2420.82</td>
      <td>10</td>
      <td>82</td>
      <td>3289.18</td>
      <td>10</td>
      <td>68</td>
      <td>868.36</td>
      <td>0.36</td>
    </tr>
  </tbody>
</table>
</div>


Open positions:


```python
display(open_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Days_To_Exp_Sell</th>
    </tr>
  </thead>
  <tbody>
  </tbody>
</table>
</div>


Profit/loss:


```python
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $2,420.82
    Total Closed Position Market Value: $3,289.18
    Net Profit/Loss: $868.36
    Percent Profit/Loss: 35.87%


#### Volatility In November 2026

Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:


```python
closed_pos, open_pos, per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val = (
    trade_period(
        exp_start_date="2027-02-01",
        exp_end_date="2027-04-30",
        trade_start_date="2026-11-01",
        trade_end_date="2026-12-31",
        x_tick_spacing=5,
        y_tick_spacing=2,
    )
)
```


    
![png](investigating-a-vix-trading-signal-part-3-trading_files/investigating-a-vix-trading-signal-part-3-trading_72_0.png)
    


Closed positions:


```python
display(closed_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Amount_Sell</th>
      <th>Quantity_Sell</th>
      <th>Days_To_Exp_Sell</th>
      <th>Realized_PnL</th>
      <th>Percent_PnL</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 02/17/2027 20.00 P</td>
      <td>2550.81</td>
      <td>10</td>
      <td>104</td>
      <td>2819.19</td>
      <td>10</td>
      <td>97</td>
      <td>268.38</td>
      <td>0.11</td>
    </tr>
    <tr>
      <th>1</th>
      <td>VIX 02/17/2027 23.00 P</td>
      <td>1420.41</td>
      <td>5</td>
      <td>89</td>
      <td>2044.59</td>
      <td>5</td>
      <td>78</td>
      <td>624.18</td>
      <td>0.44</td>
    </tr>
  </tbody>
</table>
</div>


Open positions:


```python
display(open_pos)
```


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
      <th>Symbol</th>
      <th>Amount_Buy</th>
      <th>Quantity_Buy</th>
      <th>Days_To_Exp_Buy</th>
      <th>Days_To_Exp_Sell</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VIX 03/17/2027 20.00 P</td>
      <td>1360.41</td>
      <td>5</td>
      <td>132</td>
      <td>&lt;NA&gt;</td>
    </tr>
    <tr>
      <th>1</th>
      <td>VIX 03/17/2027 22.00 P</td>
      <td>1460.41</td>
      <td>5</td>
      <td>117</td>
      <td>&lt;NA&gt;</td>
    </tr>
    <tr>
      <th>2</th>
      <td>VIX 03/17/2027 23.00 P</td>
      <td>1615.41</td>
      <td>5</td>
      <td>117</td>
      <td>&lt;NA&gt;</td>
    </tr>
    <tr>
      <th>3</th>
      <td>VIX 04/21/2027 20.00 P</td>
      <td>1400.41</td>
      <td>5</td>
      <td>167</td>
      <td>&lt;NA&gt;</td>
    </tr>
    <tr>
      <th>4</th>
      <td>VIX 04/21/2027 22.00 P</td>
      <td>1505.41</td>
      <td>5</td>
      <td>152</td>
      <td>&lt;NA&gt;</td>
    </tr>
  </tbody>
</table>
</div>


Profit/loss:


```python
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $11,313.27
    Total Closed Position Market Value: $4,863.78
    Net Profit/Loss: $892.56
    Percent Profit/Loss: 22.48%


#### Complete Trade History (Closed Positions)


```python
(
    _,
    closed_pos,
    open_pos,
    per_pnl,
    pnl,
    tot_opened_pos_mkt_val,
    tot_closed_pos_mkt_val,
) = calc_vix_trade_pnl(
    transaction_df=vix_transactions,
    exp_start_date=None,
    exp_end_date=None,
    trade_start_date=None,
    trade_end_date=None,
)

print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)
```

    Total Opened Position Market Value: $100,840.32
    Total Closed Position Market Value: $102,474.53
    Net Profit/Loss: $1,634.21
    Percent Profit/Loss: 1.62%


## References

1. https://www.cboe.com/tradable_products/vix/
2. https://github.com/ranaroussi/yfinance

## Code

{{< post-files >}}
