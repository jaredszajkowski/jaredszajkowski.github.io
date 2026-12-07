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
# Update 11/20/2026: Added the VIX/VVIX ratio and Time Between Levels sections.

# %% [markdown]
# ## Introduction

# %% [markdown]
# From the [CBOE VIX website](https://www.cboe.com/tradable_products/vix/):
#
# > "Cboe Global Markets revolutionized investing with the creation of the Cboe Volatility Index® (VIX® Index), the first benchmark index to measure the market’s expectation of future volatility. The VIX Index is based on options of the S&P 500® Index, considered the leading indicator of the broad U.S. stock market. The VIX Index is recognized as the world’s premier gauge of U.S. equity market volatility."
#
# In this tutorial, we will investigate finding a signal to use as a basis to trade the VIX. Since this post was first published, I have added a look at the ratio of the VIX to the VVIX and an analysis of the time it takes for the VIX to move between levels.

# %% [markdown]
# ## VIX Data

# %% [markdown]
# I don't have access to data for the VIX through [Nasdaq Data Link](https://www.nasdaq.com/nasdaq-data-link) or any other data source, but for our purposes Yahoo Finance is sufficient. Using the [yfinance](https://pypi.org/project/yfinance/) python module, we can pull what we need and quicky dump it to excel to retain it for future use.

# %% [markdown]
# ## Python Imports

# %%
# Standard Library
import math
import os
import sys
import warnings

from datetime import datetime
from pathlib import Path
from typing import Literal

# Data Handling
import numpy as np
import pandas as pd

# Data Visualization
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# Suppress warnings
warnings.filterwarnings("ignore")

# %%
# Add the source subdirectory to the system path to allow import config from settings.py
current_directory = Path(os.getcwd())
website_base_directory = current_directory.parent.parent.parent
src_directory = website_base_directory / "src"
sys.path.append(str(src_directory)) if str(src_directory) not in sys.path else None

# Import settings.py
from settings import config

# Add configured directories from config to path
SOURCE_DIR = config("SOURCE_DIR")
sys.path.append(str(Path(SOURCE_DIR))) if str(Path(SOURCE_DIR)) not in sys.path else None

# Add other configured directories
DATA_DIR = config("DATA_DIR")

# %% [markdown]
# ## Python Functions

# %% [markdown]
# Here are the functions needed for this project:
#
# * [df_info](/posts/reusable-extensible-python-functions-financial-data-analysis/#df_info): A simple function to display the information about a DataFrame and the first five rows and last five rows.
# * [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
# * [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
# * [plot_stats](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_stats): Generate a scatter plot for the mean OHLC prices.
# * [plot_time_series](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_time_series): Plot the time series data from a DataFrame for a specified date range and columns.
# * [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.

# %%
from df_info import df_info
from load_data import load_data
from pandas_set_decimal_places import pandas_set_decimal_places
from plot_stats import plot_stats
from plot_time_series import plot_time_series
from yf_pull_data import yf_pull_data

# %% [markdown]
# ## Data Overview (VIX)

# %% [markdown]
# ### Acquire CBOE Volatility Index (VIX) Data

# %% [markdown]
# First, let's get the data:

# %%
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

# %% [markdown]
# ### Load Data - VIX

# %% [markdown]
# Now that we have the data, let's load it up and take a look:

# %%
# Set decimal places
pandas_set_decimal_places(2)

# VIX
vix = load_data(
    base_directory=DATA_DIR,
    ticker="^VIX",
    source="Yahoo_Finance",
    asset_class="Indices",
    timeframe="day",
    file_format="excel",
)

# Set 'Date' column as datetime
vix['Date'] = pd.to_datetime(vix['Date'])

# Drop 'Volume'
vix.drop(columns = {'Volume'}, inplace = True)

# Set Date as index
vix.set_index('Date', inplace = True)

# Check to see if there are any NaN values
vix[vix['High'].isna()]

# Forward fill to clean up missing data
vix['High'] = vix['High'].ffill()

# %% [markdown]
# ### DataFrame Info - VIX

# %% [markdown]
# Now, running `df_info` gives us the following:

# %%
df_info(vix)

# %% [markdown]
# ### Statistics - VIX

# %% [markdown]
# Some interesting statistics jump out at us when we look at the mean, standard deviation, minimum, and maximum values for the full dataset:

# %%
vix_stats = vix.describe()
num_std = range(-1, 6)  # Adjusted to include -1 to 5
for num in num_std:
    vix_stats.loc[f"mean + {num} std"] = {
        'Open': vix_stats.loc['mean']['Open'] + num * vix_stats.loc['std']['Open'],
        'High': vix_stats.loc['mean']['High'] + num * vix_stats.loc['std']['High'],
        'Low': vix_stats.loc['mean']['Low'] + num * vix_stats.loc['std']['Low'],
        'Close': vix_stats.loc['mean']['Close'] + num * vix_stats.loc['std']['Close'],
    }

display(vix_stats)

# %% [markdown]
# We can also run the statistics individually for each year:

# %%
# Group by year and calculate mean and std for OHLC
vix_stats_by_year = vix.groupby(vix.index.year)[["Open", "High", "Low", "Close"]].agg(["mean", "std" ,"min", "max"])

# Flatten the column MultiIndex
vix_stats_by_year.columns = ['_'.join(col).strip() for col in vix_stats_by_year.columns.values]
vix_stats_by_year.index.name = "Year"

display(vix_stats_by_year)

# %% [markdown]
# It is interesting to see how much the mean OHLC values vary by year.
#
# And finally, we can run the statistics individually for each month:

# %%
# Group by month and calculate mean and std for OHLC
vix_stats_by_month = vix.groupby(vix.index.month)[["Open", "High", "Low", "Close"]].agg(["mean", "std", "min", "max"])

# Flatten the column MultiIndex
vix_stats_by_month.columns = ['_'.join(col).strip() for col in vix_stats_by_month.columns.values]
vix_stats_by_month.index.name = "Month"

display(vix_stats_by_month)

# %% [markdown]
# ### Deciles - VIX

# %% [markdown]
# Here are the levels for each decile, for the full dataset:

# %%
vix_deciles = vix.quantile(np.arange(0, 1.1, 0.1))
display(vix_deciles)

# %% [markdown]
# We can also run the deciles individually for each year:

# %%
# Group by year for deciles
vix_deciles_by_year = vix.groupby(vix.index.year)[["Open", "High", "Low", "Close"]].quantile(np.arange(0, 1.1, 0.1))

with pd.option_context("display.max_rows", None):
    display(vix_deciles_by_year)

# %% [markdown]
# And then comparing last year to the current year:

# %%
current_year = datetime.now().year
last_year = current_year - 1

print(f"Last year: {last_year}")
vix_deciles_last_year = vix_deciles_by_year.loc[last_year]
display(vix_deciles_last_year)

print(f"Current year: {current_year}")
vix_deciles_current_year = vix_deciles_by_year.loc[current_year]
display(vix_deciles_current_year)

# %% [markdown]
# ## Plots - VIX

# %% [markdown]
# ### Histogram Distribution - VIX

# %% [markdown]
# A quick histogram gives us the distribution for the entire dataset, along with the levels for the mean minus 1 standard deviation, mean, mean plus 1 standard deviation, mean plus 2 standard deviations, mean plus 3 standard deviations, and mean plus 4 standard deviations:

# %%
# Plotting
plt.figure(figsize=(10, 6))

# Histogram
plt.hist([vix['High']], label=['High'], bins=200, edgecolor='black', color='steelblue', alpha=0.7)
plt.hist([vix['Low']], label=['Low'], bins=200, edgecolor='black', color='lightblue', alpha=0.7)

# Plot a vertical line at the mean, mean + 1 std, and mean + 2 std
plt.axvline(vix_stats.loc['mean + -1 std']['High'], color='brown', linestyle='dashed', linewidth=1, label=f'High Mean - 1 std: {vix_stats.loc['mean + -1 std']['High']:.2f}')
plt.axvline(vix_stats.loc['mean + -1 std']['Low'], color='brown', linestyle='solid', linewidth=1, label=f'Low Mean - 1 std: {vix_stats.loc['mean + -1 std']['Low']:.2f}')

plt.axvline(vix_stats.loc['mean']['High'], color='red', linestyle='dashed', linewidth=1, label=f'High Mean: {vix_stats.loc['mean']['High']:.2f}')
plt.axvline(vix_stats.loc['mean']['Low'], color='red', linestyle='solid', linewidth=1, label=f'Low Mean: {vix_stats.loc['mean']['Low']:.2f}')

plt.axvline(vix_stats.loc['mean + 1 std']['High'], color='green', linestyle='dashed', linewidth=1, label=f'High Mean + 1 std: {vix_stats.loc['mean + 1 std']['High']:.2f}')
plt.axvline(vix_stats.loc['mean + 1 std']['Low'], color='green', linestyle='solid', linewidth=1, label=f'Low Mean + 1 std: {vix_stats.loc['mean + 1 std']['Low']:.2f}')

plt.axvline(vix_stats.loc['mean + 2 std']['High'], color='orange', linestyle='dashed', linewidth=1, label=f'High Mean + 2 std: {vix_stats.loc['mean + 2 std']['High']:.2f}')
plt.axvline(vix_stats.loc['mean + 2 std']['Low'], color='orange', linestyle='solid', linewidth=1, label=f'Low Mean + 2 std: {vix_stats.loc['mean + 2 std']['Low']:.2f}')

plt.axvline(vix_stats.loc['mean + 3 std']['High'], color='black', linestyle='dashed', linewidth=1, label=f'High Mean + 3 std: {vix_stats.loc['mean + 3 std']['High']:.2f}')
plt.axvline(vix_stats.loc['mean + 3 std']['Low'], color='black', linestyle='solid', linewidth=1, label=f'Low Mean + 3 std: {vix_stats.loc['mean + 3 std']['Low']:.2f}')

plt.axvline(vix_stats.loc['mean + 4 std']['High'], color='yellow', linestyle='dashed', linewidth=1, label=f'High Mean + 4 std: {vix_stats.loc['mean + 4 std']['High']:.2f}')
plt.axvline(vix_stats.loc['mean + 4 std']['Low'], color='yellow', linestyle='solid', linewidth=1, label=f'Low Mean + 4 std: {vix_stats.loc['mean + 4 std']['Low']:.2f}')

# Set X axis
x_tick_spacing = 5  # Specify the interval for y-axis ticks
plt.gca().xaxis.set_major_locator(MultipleLocator(x_tick_spacing))
plt.xlabel("VIX")
plt.xticks(rotation=30)

# Set Y axis
y_tick_spacing = 25  # Specify the interval for y-axis ticks
plt.gca().yaxis.set_major_locator(MultipleLocator(y_tick_spacing))
plt.ylabel("# Of Datapoints")
plt.yticks()

# Set title, layout, grid, and legend
plt.title("CBOE Volatility Index (VIX) Histogram (200 Bins)", fontsize=12)
plt.tight_layout()
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend()

# Display plot
plt.show()

# %% [markdown]
# ### Historical Data - VIX

# %% [markdown]
# Here's two plots for the dataset. The first covers 1990 - 2009, and the second 2010 - Present. This is the daily high level:

# %%
plot_time_series(
    df=vix,
    plot_start_date=None,
    plot_end_date="2009-12-31",
    plot_columns=["High", "Low"],
    title="CBOE Volatility Index (VIX), 1990 - 2009",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX",
    y_format="Decimal",
    y_format_decimal_places=0,
    y_tick_spacing=5,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %%
plot_time_series(
    df=vix,
    plot_start_date="2010-01-01",
    plot_end_date=None,
    plot_columns=["High", "Low"],
    title="CBOE Volatility Index (VIX), 2010 - Present",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX",
    y_format="Decimal",
    y_format_decimal_places=0,
    y_tick_spacing=5,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %% [markdown]
# From these plots, we can see the following:
#
# * The VIX has really only jumped above 50 several times (GFC, COVID, recently in August of 2024)
# * The highest levels (> 80) occured only during the GFC & COVID
# * Interestingly, the VIX did not ever get above 50 during the .com bubble

# %% [markdown]
# ### Stats By Year - VIX

# %% [markdown]
# Here's the plot for the mean OHLC values for the VIX by year:

# %%
plot_stats(
    stats_df=vix_stats_by_year,
    plot_columns=["Open_mean", "High_mean", "Low_mean", "Close_mean"],
    title="VIX Mean OHLC By Year",
    x_label="Year",
    x_tick_rotation=30,
    x_tick_spacing=2,
    y_label="Price",
    y_tick_spacing=2,
    grid=True,
    legend=True,
    export_plot=False,
    plot_file_name=None,
)

# %% [markdown]
# ### Stats By Month - VIX

# %% [markdown]
# Here's the plot for the mean OHLC values for the VIX by month:

# %%
plot_stats(
    stats_df=vix_stats_by_month,
    plot_columns=["Open_mean", "High_mean", "Low_mean", "Close_mean"],
    title="VIX Mean OHLC By Month",
    x_label="Month",
    x_tick_rotation=0,
    x_tick_spacing=1,
    y_label="Price",
    y_tick_spacing=1,
    grid=True,
    legend=True,
    export_plot=False,
    plot_file_name=None,
)

# %% [markdown]
# ## Data Overview (VVIX)

# %% [markdown]
# Before moving on to generating a signal, let's run the above data overview code again, but this time for the CBOE VVIX. From the [CBOE VVIX website](https://www.cboe.com/us/indices/dashboard/vvix/):
#
# "Volatility is often called a new asset class, and every asset class deserves its own volatility index.  The Cboe VVIX IndexSM represents the expected volatility of the VIX®.  VVIX derives the expected 30-day volatility of VIX by applying the VIX algorithm to VIX options."
#
# Looking at the statistics of the VVIX should give us an idea of the volatility of the VIX.

# %% [markdown]
# ### Acquire CBOE VVIX Data

# %% [markdown]
# First, let's get the data:

# %%
yf_pull_data(
    base_directory=DATA_DIR,
    ticker="^VVIX",
    adjusted=True,
    source="Yahoo_Finance",
    asset_class="Indices",
    excel_export=True,
    pickle_export=True,
    output_confirmation=True,
)

# %% [markdown]
# ### Load Data - VVIX

# %% [markdown]
# Now that we have the data, let's load it up and take a look:

# %%
# Set decimal places
pandas_set_decimal_places(2)

# VVIX
vvix = load_data(
    base_directory=DATA_DIR,
    ticker="^VVIX",
    source="Yahoo_Finance",
    asset_class="Indices",
    timeframe="day",
    file_format="excel",
)

# Set 'Date' column as datetime
vvix['Date'] = pd.to_datetime(vvix['Date'])

# Drop 'Volume'
vvix.drop(columns = {'Volume'}, inplace = True)

# Set Date as index
vvix.set_index('Date', inplace = True)

# Check to see if there are any NaN values
vvix[vvix['High'].isna()]

# Forward fill to clean up missing data
vvix['High'] = vvix['High'].ffill()

# %% [markdown]
# ### DataFrame Info - VVIX

# %% [markdown]
# Now, running `df_info` gives us the following:

# %%
df_info(vvix)

# %% [markdown]
# ### Statistics - VVIX

# %% [markdown]
# Here are the statistics for the VVIX, generated in the same manner as above for the VIX:

# %%
vvix_stats = vvix.describe()
num_std = [-1, 0, 1, 2, 3, 4, 5]
for num in num_std:
    vvix_stats.loc[f"mean + {num} std"] = {
        'Open': vvix_stats.loc['mean']['Open'] + num * vvix_stats.loc['std']['Open'],
        'High': vvix_stats.loc['mean']['High'] + num * vvix_stats.loc['std']['High'],
        'Low': vvix_stats.loc['mean']['Low'] + num * vvix_stats.loc['std']['Low'],
        'Close': vvix_stats.loc['mean']['Close'] + num * vvix_stats.loc['std']['Close'],
    }
display(vvix_stats)

# %% [markdown]
# We can also run the statistics individually for each year:

# %%
# Group by year and calculate mean and std for OHLC
vvix_stats_by_year = vvix.groupby(vvix.index.year)[["Open", "High", "Low", "Close"]].agg(["mean", "std", "min", "max"])

# Flatten the column MultiIndex
vvix_stats_by_year.columns = ['_'.join(col).strip() for col in vvix_stats_by_year.columns.values]
vvix_stats_by_year.index.name = "Year"

display(vvix_stats_by_year)

# %% [markdown]
# And finally, we can run the statistics individually for each month:

# %%
# Group by month and calculate mean and std for OHLC
vvix_stats_by_month = vvix.groupby(vvix.index.month)[["Open", "High", "Low", "Close"]].agg(["mean", "std", "min", "max"])

# Flatten the column MultiIndex
vvix_stats_by_month.columns = ['_'.join(col).strip() for col in vvix_stats_by_month.columns.values]
vvix_stats_by_month.index.name = "Month"

display(vvix_stats_by_month)

# %% [markdown]
# ### Deciles - VVIX

# %% [markdown]
# Here are the levels for each decile, for the full dataset:

# %%
vvix_deciles = vvix.quantile(np.arange(0, 1.1, 0.1))
display(vvix_deciles)

# %% [markdown]
# ## Plots - VVIX

# %% [markdown]
# ### Histogram Distribution - VVIX

# %% [markdown]
# A quick histogram gives us the distribution for the entire dataset, along with the levels for the mean minus 1 standard deviation, mean, mean plus 1 standard deviation, mean plus 2 standard deviations, mean plus 3 standard deviations, and mean plus 4 standard deviations:

# %%
# Plotting
plt.figure(figsize=(10, 6))

# Histogram
plt.hist([vvix['High']], label=['High'], bins=200, edgecolor='black', color='steelblue', alpha=0.7)
plt.hist([vvix['Low']], label=['Low'], bins=200, edgecolor='black', color='lightblue', alpha=0.7)

# Plot a vertical line at the mean, mean + 1 std, and mean + 2 std
plt.axvline(vvix_stats.loc['mean + -1 std']['High'], color='brown', linestyle='dashed', linewidth=1, label=f'High Mean - 1 std: {vvix_stats.loc['mean + -1 std']['High']:.2f}')
plt.axvline(vvix_stats.loc['mean + -1 std']['Low'], color='brown', linestyle='solid', linewidth=1, label=f'Low Mean - 1 std: {vvix_stats.loc['mean + -1 std']['Low']:.2f}')

plt.axvline(vvix_stats.loc['mean']['High'], color='red', linestyle='dashed', linewidth=1, label=f'High Mean: {vvix_stats.loc['mean']['High']:.2f}')
plt.axvline(vvix_stats.loc['mean']['Low'], color='red', linestyle='solid', linewidth=1, label=f'Low Mean: {vvix_stats.loc['mean']['Low']:.2f}')

plt.axvline(vvix_stats.loc['mean + 1 std']['High'], color='green', linestyle='dashed', linewidth=1, label=f'High Mean + 1 std: {vvix_stats.loc['mean + 1 std']['High']:.2f}')
plt.axvline(vvix_stats.loc['mean + 1 std']['Low'], color='green', linestyle='solid', linewidth=1, label=f'Low Mean + 1 std: {vvix_stats.loc['mean + 1 std']['Low']:.2f}')

plt.axvline(vvix_stats.loc['mean + 2 std']['High'], color='orange', linestyle='dashed', linewidth=1, label=f'High Mean + 2 std: {vvix_stats.loc['mean + 2 std']['High']:.2f}')
plt.axvline(vvix_stats.loc['mean + 2 std']['Low'], color='orange', linestyle='solid', linewidth=1, label=f'Low Mean + 2 std: {vvix_stats.loc['mean + 2 std']['Low']:.2f}')

plt.axvline(vvix_stats.loc['mean + 3 std']['High'], color='black', linestyle='dashed', linewidth=1, label=f'High Mean + 3 std: {vvix_stats.loc['mean + 3 std']['High']:.2f}')
plt.axvline(vvix_stats.loc['mean + 3 std']['Low'], color='black', linestyle='solid', linewidth=1, label=f'Low Mean + 3 std: {vvix_stats.loc['mean + 3 std']['Low']:.2f}')

plt.axvline(vvix_stats.loc['mean + 4 std']['High'], color='yellow', linestyle='dashed', linewidth=1, label=f'High Mean + 4 std: {vvix_stats.loc['mean + 4 std']['High']:.2f}')
plt.axvline(vvix_stats.loc['mean + 4 std']['Low'], color='yellow', linestyle='solid', linewidth=1, label=f'Low Mean + 4 std: {vvix_stats.loc['mean + 4 std']['Low']:.2f}')

# Set X axis
x_tick_spacing = 10  # Specify the interval for x-axis ticks
plt.gca().xaxis.set_major_locator(MultipleLocator(x_tick_spacing))
plt.xlabel("VVIX")
plt.xticks(rotation=30)

# Set Y axis
y_tick_spacing = 15  # Specify the interval for y-axis ticks
plt.gca().yaxis.set_major_locator(MultipleLocator(y_tick_spacing))
plt.ylabel("# Of Datapoints")
plt.yticks()

# Set title, layout, grid, and legend
plt.title("CBOE VVIX Histogram (200 Bins)")
plt.tight_layout()
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend()

# Display plot
plt.show()

# %% [markdown]
# ### Historical Data - VVIX

# %% [markdown]
# Here's two plots for the dataset. The first covers 2007 - 2016, and the second 2017 - Present. This is the daily high level:

# %%
plot_time_series(
    df=vvix,
    plot_start_date=None,
    plot_end_date="2016-12-31",
    plot_columns=["High", "Low"],
    title="CBOE VVIX, 2007 - 2016",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX",
    y_format="Decimal",
    y_format_decimal_places=0,
    y_tick_spacing=15,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %%
plot_time_series(
    df=vvix,
    plot_start_date="2017-01-01",
    plot_end_date=None,
    plot_columns=["High", "Low"],
    title="CBOE VVIX, 2017 - Present",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX",
    y_format="Decimal",
    y_format_decimal_places=0,
    y_tick_spacing=15,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %% [markdown]
# ### Stats By Year - VVIX

# %% [markdown]
# Here's the plot for the mean OHLC values for the VVIX by year:

# %%
plot_stats(
    stats_df=vvix_stats_by_year,
    plot_columns=["Open_mean", "High_mean", "Low_mean", "Close_mean"],
    title="VVIX Mean OHLC By Year",
    x_label="Year",
    x_tick_rotation=45,
    x_tick_spacing=1,
    y_label="Price",
    y_tick_spacing=5,
    grid=True,
    legend=True,
    export_plot=False,
    plot_file_name=None,
)

# %% [markdown]
# ### Stats By Month - VVIX

# %% [markdown]
# Here's the plot for the mean OHLC values for the VVIX by month:

# %%
plot_stats(
    stats_df=vvix_stats_by_month,
    plot_columns=["Open_mean", "High_mean", "Low_mean", "Close_mean"],
    title="VVIX Mean OHLC By Month",
    x_label="Month",
    x_tick_rotation=0,
    x_tick_spacing=1,
    y_label="Price",
    y_tick_spacing=1,
    grid=True,
    legend=True,
    export_plot=False,
    plot_file_name=None,
)

# %% [markdown]
# ## Data Overview (VIX/VVIX)

# %% [markdown]
# With both datasets loaded, we can also look at the ratio of the VIX to the VVIX. Merging the two datasets on date and dividing the VIX by the VVIX gives a ratio for each of the open, high, low, and close levels.

# %% [markdown]
# ### Merge VIX & VVIX Data

# %%
# Merge VIX and VVIX dataframes on Date
vix_over_vvix = pd.merge(vix, vvix, left_index=True, right_index=True, suffixes=('_VIX', '_VVIX'))

# Calc VIX/VVIX ratios
vix_over_vvix['Close_VIX_to_VVIX_Ratio'] = vix_over_vvix['Close_VIX'] / vix_over_vvix['Close_VVIX']
vix_over_vvix['High_VIX_to_VVIX_Ratio'] = vix_over_vvix['High_VIX'] / vix_over_vvix['High_VVIX']
vix_over_vvix['Low_VIX_to_VVIX_Ratio'] = vix_over_vvix['Low_VIX'] / vix_over_vvix['Low_VVIX']
vix_over_vvix['Open_VIX_to_VVIX_Ratio'] = vix_over_vvix['Open_VIX'] / vix_over_vvix['Open_VVIX']

# Drop VIX and VVIX columns, keep only ratio columns
vix_over_vvix = vix_over_vvix[['Close_VIX_to_VVIX_Ratio', 'High_VIX_to_VVIX_Ratio', 'Low_VIX_to_VVIX_Ratio', 'Open_VIX_to_VVIX_Ratio']]

# %% [markdown]
# ### DataFrame Info - VIX/VVIX

# %%
df_info(vix_over_vvix)

# %% [markdown]
# ### Statistics - VIX/VVIX

# %%
vix_over_vvix_stats = vix_over_vvix.describe()
num_std = [-1, 0, 1, 2, 3, 4, 5]
for num in num_std:
    vix_over_vvix_stats.loc[f"mean + {num} std"] = {
        'Open_VIX_to_VVIX_Ratio': vix_over_vvix_stats.loc['mean']['Open_VIX_to_VVIX_Ratio'] + num * vix_over_vvix_stats.loc['std']['Open_VIX_to_VVIX_Ratio'],
        'High_VIX_to_VVIX_Ratio': vix_over_vvix_stats.loc['mean']['High_VIX_to_VVIX_Ratio'] + num * vix_over_vvix_stats.loc['std']['High_VIX_to_VVIX_Ratio'],
        'Low_VIX_to_VVIX_Ratio': vix_over_vvix_stats.loc['mean']['Low_VIX_to_VVIX_Ratio'] + num * vix_over_vvix_stats.loc['std']['Low_VIX_to_VVIX_Ratio'],
        'Close_VIX_to_VVIX_Ratio': vix_over_vvix_stats.loc['mean']['Close_VIX_to_VVIX_Ratio'] + num * vix_over_vvix_stats.loc['std']['Close_VIX_to_VVIX_Ratio'],
    }

display(vix_over_vvix_stats)

# %% [markdown]
# ### Deciles - VIX/VVIX

# %%
vix_over_vvix_deciles = vix_over_vvix.quantile(np.arange(0, 1.1, 0.1))
display(vix_over_vvix_deciles)

# %% [markdown]
# ## Plots - VIX/VVIX

# %% [markdown]
# ### Histogram Distribution - VIX/VVIX

# %%
# Plotting
plt.figure(figsize=(10, 6))

# Histogram
plt.hist([vix_over_vvix['High_VIX_to_VVIX_Ratio']], label=['High_VIX_to_VVIX_Ratio'], bins=200, edgecolor='black', color='steelblue', alpha=0.7)
plt.hist([vix_over_vvix['Low_VIX_to_VVIX_Ratio']], label=['Low_VIX_to_VVIX_Ratio'], bins=200, edgecolor='black', color='lightblue', alpha=0.7)

# Plot a vertical line at the mean, mean + 1 std, and mean + 2 std
plt.axvline(vix_over_vvix_stats.loc['mean + -1 std']['High_VIX_to_VVIX_Ratio'], color='brown', linestyle='dashed', linewidth=1, label=f'High Mean - 1 std: {vix_over_vvix_stats.loc['mean + -1 std']['High_VIX_to_VVIX_Ratio']:.2f}')
plt.axvline(vix_over_vvix_stats.loc['mean + -1 std']['Low_VIX_to_VVIX_Ratio'], color='brown', linestyle='solid', linewidth=1, label=f'Low Mean - 1 std: {vix_over_vvix_stats.loc['mean + -1 std']['Low_VIX_to_VVIX_Ratio']:.2f}')

plt.axvline(vix_over_vvix_stats.loc['mean']['High_VIX_to_VVIX_Ratio'], color='red', linestyle='dashed', linewidth=1, label=f'High Mean: {vix_over_vvix_stats.loc['mean']['High_VIX_to_VVIX_Ratio']:.2f}')
plt.axvline(vix_over_vvix_stats.loc['mean']['Low_VIX_to_VVIX_Ratio'], color='red', linestyle='solid', linewidth=1, label=f'Low Mean: {vix_over_vvix_stats.loc['mean']['Low_VIX_to_VVIX_Ratio']:.2f}')

plt.axvline(vix_over_vvix_stats.loc['mean + 1 std']['High_VIX_to_VVIX_Ratio'], color='green', linestyle='dashed', linewidth=1, label=f'High Mean + 1 std: {vix_over_vvix_stats.loc['mean + 1 std']['High_VIX_to_VVIX_Ratio']:.2f}')
plt.axvline(vix_over_vvix_stats.loc['mean + 1 std']['Low_VIX_to_VVIX_Ratio'], color='green', linestyle='solid', linewidth=1, label=f'Low Mean + 1 std: {vix_over_vvix_stats.loc['mean + 1 std']['Low_VIX_to_VVIX_Ratio']:.2f}')

plt.axvline(vix_over_vvix_stats.loc['mean + 2 std']['High_VIX_to_VVIX_Ratio'], color='orange', linestyle='dashed', linewidth=1, label=f'High Mean + 2 std: {vix_over_vvix_stats.loc['mean + 2 std']['High_VIX_to_VVIX_Ratio']:.2f}')
plt.axvline(vix_over_vvix_stats.loc['mean + 2 std']['Low_VIX_to_VVIX_Ratio'], color='orange', linestyle='solid', linewidth=1, label=f'Low Mean + 2 std: {vix_over_vvix_stats.loc['mean + 2 std']['Low_VIX_to_VVIX_Ratio']:.2f}')

plt.axvline(vix_over_vvix_stats.loc['mean + 3 std']['High_VIX_to_VVIX_Ratio'], color='black', linestyle='dashed', linewidth=1, label=f'High Mean + 3 std: {vix_over_vvix_stats.loc['mean + 3 std']['High_VIX_to_VVIX_Ratio']:.2f}')
plt.axvline(vix_over_vvix_stats.loc['mean + 3 std']['Low_VIX_to_VVIX_Ratio'], color='black', linestyle='solid', linewidth=1, label=f'Low Mean + 3 std: {vix_over_vvix_stats.loc['mean + 3 std']['Low_VIX_to_VVIX_Ratio']:.2f}')

plt.axvline(vix_over_vvix_stats.loc['mean + 4 std']['High_VIX_to_VVIX_Ratio'], color='yellow', linestyle='dashed', linewidth=1, label=f'High Mean + 4 std: {vix_over_vvix_stats.loc['mean + 4 std']['High_VIX_to_VVIX_Ratio']:.2f}')
plt.axvline(vix_over_vvix_stats.loc['mean + 4 std']['Low_VIX_to_VVIX_Ratio'], color='yellow', linestyle='solid', linewidth=1, label=f'Low Mean + 4 std: {vix_over_vvix_stats.loc['mean + 4 std']['Low_VIX_to_VVIX_Ratio']:.2f}')

# Set X axis
x_tick_spacing = 0.05  # Specify the interval for y-axis ticks
plt.gca().xaxis.set_major_locator(MultipleLocator(x_tick_spacing))
plt.xlabel("VIX/VVIX")
plt.xticks(rotation=0)

# Set Y axis
y_tick_spacing = 25  # Specify the interval for y-axis ticks
plt.gca().yaxis.set_major_locator(MultipleLocator(y_tick_spacing))
plt.ylabel("# Of Datapoints")
plt.yticks()

# Set title, layout, grid, and legend
plt.title("CBOE VIX/VVIX Histogram (200 Bins)")
plt.tight_layout()
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend()

# Display plot
plt.show()

# %% [markdown]
# ### Historical Data - VIX/VVIX

# %%
plot_time_series(
    df=vix_over_vvix,
    plot_start_date=None,
    plot_end_date="2016-12-31",
    plot_columns=["High_VIX_to_VVIX_Ratio", "Low_VIX_to_VVIX_Ratio"],
    title="CBOE VIX/VVIX, 2007 - 2016",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX/VVIX",
    y_format="Decimal",
    y_format_decimal_places=2,
    y_tick_spacing=0.10,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %%
plot_time_series(
    df=vix_over_vvix,
    plot_start_date="2017-01-01",
    plot_end_date=None,
    plot_columns=["High_VIX_to_VVIX_Ratio", "Low_VIX_to_VVIX_Ratio"],
    title="CBOE VIX/VVIX, 2017 - Present",
    x_label="Date",
    x_format="Year",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX/VVIX",
    y_format="Decimal",
    y_format_decimal_places=2,
    y_tick_spacing=0.10,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %%
plot_time_series(
    df=vix_over_vvix,
    plot_start_date="2024-01-01",
    plot_end_date=None,
    plot_columns=["High_VIX_to_VVIX_Ratio", "Low_VIX_to_VVIX_Ratio"],
    title="CBOE VIX/VVIX, 2024 - Present",
    x_label="Date",
    x_format="Month",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX/VVIX",
    y_format="Decimal",
    y_format_decimal_places=2,
    y_tick_spacing=0.05,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %%
plot_time_series(
    df=vix_over_vvix,
    plot_start_date="2025-01-01",
    plot_end_date=None,
    plot_columns=["High_VIX_to_VVIX_Ratio", "Low_VIX_to_VVIX_Ratio"],
    title="CBOE VIX/VVIX, 2025 - Present",
    x_label="Date",
    x_format="Month",
    x_tick_spacing=1,
    x_tick_start=None,
    x_tick_rotation=30,
    y_label="VIX/VVIX",
    y_format="Decimal",
    y_format_decimal_places=2,
    y_tick_spacing=0.05,
    y_tick_rotation=0,
    grid=True,
    legend=True,
    export_plot=False,
)

# %% [markdown]
# ## Time Between Levels

# %% [markdown]
# Another way to look at the VIX is how long it takes to move from one level to another. The `compute_waits` function below finds every day where the daily high meets a starting condition (for example, a high at or below 15), and then measures the number of trading days and calendar days until the daily high next meets an ending condition (for example, a high at or above 20).

# %%
Op = Literal["==", ">=", ">", "<=", "<"]

def compare(value: float, threshold: float, op: Op) -> bool:
    if op == "==":
        return value == threshold
    if op == ">=":
        return value >= threshold
    if op == ">":
        return value > threshold
    if op == "<=":
        return value <= threshold
    if op == "<":
        return value < threshold
    raise ValueError(f"Unsupported op: {op}")

def compute_waits(
    df: pd.DataFrame,
    high_col: str = "High",
    trigger_a: float = 20.0,
    trigger_b: float = 20.0,
    op_a: Op = ">=",
    op_b: Op = ">=",
    strictly_after: bool = True,
) -> pd.DataFrame:
    """
    For each day i where df[high_col] op_a trigger_a, find the next day j
    (j > i if strictly_after else j >= i) where df[high_col] op_b trigger_b.
    """
    df = df.sort_index()
    idx = df.index
    highs = df[high_col].values
    n = len(df)

    rows = []
    for i in range(n):
        if compare(highs[i], trigger_a, op_a):
            start_j = i + 1 if strictly_after else i
            j_found = None
            for j in range(start_j, n):
                if compare(highs[j], trigger_b, op_b):
                    j_found = j
                    break

            if j_found is None:
                next_date = pd.NaT if isinstance(idx, pd.DatetimeIndex) else None
                next_high = math.nan
                wait_td = math.nan
                wait_cd = math.nan
            else:
                next_date = idx[j_found]
                next_high = float(highs[j_found])
                wait_td = j_found - i
                if isinstance(idx, pd.DatetimeIndex):
                    wait_cd = (idx[j_found].normalize() - idx[i].normalize()).days
                else:
                    wait_cd = math.nan

            rows.append(
                {
                    "date_a": idx[i],
                    "high_at_a": float(highs[i]),
                    "date_b": next_date,
                    "high_at_b": next_high,
                    "wait_trading_days": wait_td,
                    "wait_calendar_days": wait_cd,
                }
            )

    return pd.DataFrame(rows)


# %% [markdown]
# When the daily high is at or below 15, how long until the next daily high at or above 20?

# %%
res_lt15_to_gt20 = compute_waits(
    df=vix,
    high_col="High",
    trigger_a=15,
    trigger_b=20,
    op_a="<=",
    op_b=">=",
    strictly_after=True,
)

display(res_lt15_to_gt20)

# %% [markdown]
# Here's the distribution of those wait times, in trading days:

# %%
# Plot histogram for wait times
plt.figure(figsize=(10, 6))
plt.hist(res_lt15_to_gt20['wait_trading_days'].dropna(), bins=200, alpha=0.5, label='LT 15 to GT 20')
plt.xlabel('Days')
plt.ylabel('Frequency')
plt.title('Wait Times for VIX Highs')
plt.legend()
plt.show()


# %% [markdown]
# The empirical cumulative distribution function (CDF) of the wait times gives the probability that the wait is less than or equal to a given number of trading days:

# %%
def compute_wait_cdf(
    waits_df: pd.DataFrame,
    column: str = "wait_trading_days",
) -> pd.DataFrame:
    """
    Compute the empirical CDF for wait times.

    Returns a DataFrame with:
      - 'wait': unique wait values (sorted)
      - 'count': frequency for each wait
      - 'cdf': cumulative probability P(Wait <= x)
      - 'ccdf': complementary CDF = 1 - cdf (P(Wait > x))
    """
    # Drop NaNs; don't cast to int (keep original type)
    waits = waits_df[column].dropna().to_numpy()
    if waits.size == 0:
        return pd.DataFrame(columns=["wait", "count", "cdf", "ccdf"])

    # Unique values and counts
    vals, counts = np.unique(waits, return_counts=True)
    cum_counts = np.cumsum(counts)
    n = waits.size
    cdf = cum_counts / n
    ccdf = 1.0 - cdf

    out = pd.DataFrame(
        {"wait": vals, "count": counts, "cdf": cdf, "ccdf": ccdf}
    )
    return out


# %%
cdf_df = compute_wait_cdf(
    waits_df=res_lt15_to_gt20,
    column="wait_trading_days",
)

display(cdf_df)

# %%
# Plot CDF
plt.figure(figsize=(10, 6))
plt.plot(cdf_df['wait'], cdf_df['cdf'])
plt.title('CDF of LT 15 to GT 20')
plt.xlabel('Wait')
plt.ylabel('CDF')
plt.grid()
plt.show()


# %% [markdown]
# Taking a different approach, we can compute the empirical probability that the VIX reaches a given daily high within a given number of trading days, across all starting days in the dataset. The rows of the table are the horizons (in trading days), and the columns are the threshold levels:

# %%
def empirical_hit_probabilities(
    df: pd.DataFrame,
    high_col: str,
    thresholds,
    horizons,
) -> pd.DataFrame:

    """
    Compute empirical probability of reaching a threshold high within given horizons.

    Parameters
    ----------
    df : pd.DataFrame
        Sorted daily data with a High column.
    high_col : str
        Name of the column with daily highs.
    thresholds : list of floats
        Target levels (e.g. [18,19,20,21,22]).
    horizons : list of ints
        Lookahead windows in trading days.

    Returns
    -------
    pd.DataFrame
        Rows = horizons, Cols = thresholds, entries = probability [0,1].
    """

    df = df.sort_index()
    highs = df[high_col].values
    n = len(highs)

    probs = pd.DataFrame(index=horizons, columns=thresholds, dtype=float)

    for h in horizons:
        valid_starts = n - h  # last h days have incomplete windows
        if valid_starts <= 0:
            continue
        window_max = np.array([highs[i+1:i+h+1].max() for i in range(valid_starts)])
        # note: exclude same day (i+1:...) so it's "future" only
        for thr in thresholds:
            hits = (window_max >= thr).sum()
            probs.loc[h, thr] = hits / valid_starts

    return probs


# %%
probs = empirical_hit_probabilities(
    df=vix,
    high_col="High",
    thresholds=range(15, 35),
    horizons=range(5, 101, 5),
)

display(probs)


# %% [markdown]
# Finally, we can condition those probabilities on the current level of the VIX. Instead of using every day in the dataset as a starting point, `conditional_hit_probabilities` only uses the days where the daily high was within a tolerance of a given level:

# %%
def conditional_hit_probabilities(
    df: pd.DataFrame,
    today_high: float,
    high_col: str,
    thresholds,
    horizons,
    tolerance: float,  # how close history must be to today's high
) -> pd.DataFrame:

    """
    Conditional probability of hitting thresholds within horizons,
    given today's high is near `today_high`.

    Parameters
    ----------
    df : pd.DataFrame
        Daily data with highs.
    today_high : float
        Today's observed high.
    high_col : str
        Column containing the daily highs.
    thresholds : list of floats
        Target levels to evaluate (e.g., [18,19,20,...]).
    horizons : list of ints
        Lookahead windows (in trading days).
    tolerance : float
        Acceptable deviation from today's high when finding historical analogues.

    Returns
    -------
    pd.DataFrame
        Probabilities indexed by horizon (rows) and thresholds (columns).
    """

    df = df.sort_index()
    highs = df[high_col].values
    n = len(highs)

    # Find indices where the high ~ today's high
    candidates = np.where((highs >= today_high - tolerance) & (highs <= today_high + tolerance))[0]
    if len(candidates) == 0:
        raise ValueError("No historical days found within tolerance of today's high")

    probs = pd.DataFrame(index=horizons, columns=thresholds, dtype=float)

    for h in horizons:
        valid_hits = 0
        total = 0
        for i in candidates:
            if i + h < n:  # need full window
                window_max = highs[i+1:i+h+1].max()  # strictly future days
                for thr in thresholds:
                    if np.isnan(probs.loc[h, thr]):
                        probs.loc[h, thr] = 0.0
                    if window_max >= thr:
                        probs.loc[h, thr] += 1
                total += 1
        if total > 0:
            probs.loc[h] /= total  # normalize to probability
        else:
            probs.loc[h] = np.nan  # no valid examples

    return probs


# %% [markdown]
# Using the previous trading day's high as an example:

# %%
# Get yesterday's high as an example
yesterday = vix.iloc[-2]
yesterday_high = vix['High'].iloc[-2]

display(yesterday)
display(yesterday_high)

cond_probs = conditional_hit_probabilities(
    df=vix,
    today_high=yesterday_high,
    high_col="High",
    thresholds=range(15, 31),
    horizons=range(5, 71, 5),
    tolerance=0.25
)

display(cond_probs)

# %% [markdown]
# ## References

# %% [markdown]
# 1. https://www.cboe.com/tradable_products/vix/
# 2. https://github.com/ranaroussi/yfinance
