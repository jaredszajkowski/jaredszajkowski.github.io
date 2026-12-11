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
# I have recently started trading based on the ideas from [part 2](/posts/investigating-a-vix-trading-signal-part-2-finding-a-signal/), using the following as guidelines:
#
# * Look for opportunities when the VIX is the 7 - 10th deciles to buy puts, opening positions during the VIX spikes and closing them as volatility comes back down
# * Look for opportunities when the VIX is in the 1 - 4th deciles to buy calls during periods of lower volatility based on seasonality
# * When volatility spikes, sell call spreads and buy puts
# * When volatility is low, buy calls
# * Open positions with 2, 3, and 4 months to expiration
# * Close positions within 4 - 5 weeks of expiration to avoid theta drag
#
# The executed trades, closed positions, and open positions listed below are all automated updates from the transaction history exports from Schwab. The exported CSV files are available in the GitHub repository.

# %% [markdown]
# ## Python Imports

# %%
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

# %% [markdown]
# ## Python Functions

# %% [markdown]
# Here are the functions needed for this project:
#
# * [calc_vix_trade_pnl](/posts/reusable-extensible-python-functions-financial-data-analysis/#calc_vix_trade_pnl): Calculates the profit/loss from VIX options trades.
# * [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
# * [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
# * [plot_vix_with_trades](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_vix_with_trades): Plot the VIX daily high and low prices, along with the VIX spikes, and trades.
# * [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.

# %%
from calc_vix_trade_pnl import calc_vix_trade_pnl
from load_data import load_data
from pandas_set_decimal_places import pandas_set_decimal_places
from plot_vix_with_trades import plot_vix_with_trades
from yf_pull_data import yf_pull_data

# %% [markdown]
# ## Load Data

# %% [markdown]
# The trade plots below show the VIX levels and the spikes (signals) from [part 2](/posts/investigating-a-vix-trading-signal-part-2-finding-a-signal/), so we'll start by loading the VIX data and computing the spike level based on the 10 day SMA of the daily high:

# %%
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

# %% [markdown]
# ## Trading History

# %% [markdown]
# ### Trades Executed

# %% [markdown]
# Here are the trades executed to date, with any comments related to execution, market sentiment, reason for opening/closing position, VIX level, etc.

# %%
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


# %% [markdown]
# Each of the periods below uses the following function, which calculates the closed and open positions and the profit/loss for the trades within a range of expiration dates and trade dates, and then plots the trades along with the VIX levels:


# %%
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


# %% [markdown]
# #### Volatility In August 2024

# %% [markdown]
# Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:

# %%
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

# %% [markdown]
# Closed positions:

# %%
display(closed_pos)

# %% [markdown]
# Open positions:

# %%
display(open_pos)

# %% [markdown]
# Profit/loss:

# %%
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)

# %% [markdown]
# #### Volatility In March 2025

# %% [markdown]
# Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:

# %%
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

# %% [markdown]
# Closed positions:

# %%
display(closed_pos)

# %% [markdown]
# Open positions:

# %%
display(open_pos)

# %% [markdown]
# Profit/loss:

# %%
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)

# %% [markdown]
# #### Volatility In April 2025

# %% [markdown]
# Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:

# %%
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

# %% [markdown]
# Closed positions:

# %%
display(closed_pos)

# %% [markdown]
# Open positions:

# %%
display(open_pos)

# %% [markdown]
# Profit/loss:

# %%
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)

# %% [markdown]
# #### Low Volatility In June, July, August, September, October, November 2025

# %% [markdown]
# Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:

# %%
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

# %% [markdown]
# Closed positions:

# %%
display(closed_pos)

# %% [markdown]
# Open positions:

# %%
display(open_pos)

# %% [markdown]
# Profit/loss:

# %%
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)

# %% [markdown]
# #### Low Volatility In December 2025

# %% [markdown]
# Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:

# %%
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

# %% [markdown]
# Closed positions:

# %%
display(closed_pos)

# %% [markdown]
# Open positions:

# %%
display(open_pos)

# %% [markdown]
# Profit/loss:

# %%
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)

# %% [markdown]
# #### Volatility In March, April 2026

# %% [markdown]
# Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:

# %%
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

# %% [markdown]
# Closed positions:

# %%
display(closed_pos)

# %% [markdown]
# Open positions:

# %%
display(open_pos)

# %% [markdown]
# Profit/loss:

# %%
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)

# %% [markdown]
# #### Volatility In November 2026

# %% [markdown]
# Plot with VIX high/low, trade side, VIX option, and VIX level at trade date/time:

# %%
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

# %% [markdown]
# Closed positions:

# %%
display(closed_pos)

# %% [markdown]
# Open positions:

# %%
display(open_pos)

# %% [markdown]
# Profit/loss:

# %%
print_pnl(per_pnl, pnl, tot_opened_pos_mkt_val, tot_closed_pos_mkt_val)

# %% [markdown]
# #### Complete Trade History (Closed Positions)

# %%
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

# %% [markdown]
# ## References

# %% [markdown]
# 1. https://www.cboe.com/tradable_products/vix/
# 2. https://github.com/ranaroussi/yfinance
