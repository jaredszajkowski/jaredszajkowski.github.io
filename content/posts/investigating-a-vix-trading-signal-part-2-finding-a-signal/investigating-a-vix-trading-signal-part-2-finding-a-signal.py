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
# ## Introduction

# %% [markdown]
# Continuing from where we left off in [part 1](/posts/investigating-a-vix-trading-signal-part-1-vix-and-vvix/), we will now consider the idea of a spike level in the VIX and how we might use a spike level to generate a signal. These elevated levels usually occur during market sell-off events or longer term drawdowns in the S&P 500. Sometimes the VIX reverts to recent levels after a spike, but other times levels remain elevated for weeks or even months.

# %% [markdown]
# ## Python Imports

# %%
# Standard Library
import os
import sys
import warnings

from pathlib import Path

# Data Handling
import numpy as np
import pandas as pd

# Data Visualization
import matplotlib.dates as mdates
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
(
    sys.path.append(str(Path(SOURCE_DIR)))
    if str(Path(SOURCE_DIR)) not in sys.path
    else None
)

# Add other configured directories
DATA_DIR = config("DATA_DIR")

# %% [markdown]
# ## Python Functions

# %% [markdown]
# Here are the functions needed for this project:
#
# * [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
# * [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
# * [plot_time_series](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_time_series): Plot the time series data from a DataFrame for a specified date range and columns.
# * [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.

# %%
from load_data import load_data
from pandas_set_decimal_places import pandas_set_decimal_places
from plot_time_series import plot_time_series
from yf_pull_data import yf_pull_data

# %% [markdown]
# ## Load Data

# %% [markdown]
# We'll start by pulling and loading the VIX and VVIX data in the same manner as in [part 1](/posts/investigating-a-vix-trading-signal-part-1-vix-and-vvix/):

# %%
# Set decimal places
pandas_set_decimal_places(2)

for ticker in ["^VIX", "^VVIX"]:
    yf_pull_data(
        base_directory=DATA_DIR,
        ticker=ticker,
        adjusted=True,
        source="Yahoo_Finance",
        asset_class="Indices",
        excel_export=True,
        pickle_export=True,
        output_confirmation=True,
    )


def load_index(ticker):
    df = load_data(
        base_directory=DATA_DIR,
        ticker=ticker,
        source="Yahoo_Finance",
        asset_class="Indices",
        timeframe="day",
        file_format="excel",
    )

    # Set 'Date' column as datetime
    df["Date"] = pd.to_datetime(df["Date"])

    # Drop 'Volume'
    df.drop(columns={"Volume"}, inplace=True)

    # Set Date as index
    df.set_index("Date", inplace=True)

    # Forward fill to clean up missing data
    df["High"] = df["High"].ffill()

    return df


vix = load_index("^VIX")
vvix = load_index("^VVIX")

# %% [markdown]
# ## Investigating A Signal

# %% [markdown]
# ### Determining A Spike Level

# %% [markdown]
# We will start the 10 day simple moving average (SMA) of the daily high level to get an idea of what is happening recently with the VIX. We'll then pick an arbitrary spike level (25% above the 10 day SMA), and our signal is generated if the VIX hits a level that is above the spike threshold.
#
# The idea is that the 10 day SMA will smooth out the recent short term volatility in the VIX, and therefore any gradual increases in the VIX are not interpreted as spike events.
#
# We also will generate the 20 and 50 day SMAs for reference, and again to see what is happening with the level of the VIX over slightly longer timeframes.
#
# Here's the code for the above:

# %%
# Define the spike multiplier for detecting significant spikes
spike_level = 1.25

# ============================
# Simple Moving Averages (SMA)
# ============================

# Calculate 10-period SMA of 'High'
vix["High_SMA_10"] = vix["High"].rolling(window=10).mean()

# Shift the 10-period SMA by 1 to compare with current 'High'
vix["High_SMA_10_Shift"] = vix["High_SMA_10"].shift(1)

# Calculate the spike level based on shifted SMA and spike multiplier
vix["Spike_Level_SMA"] = vix["High_SMA_10_Shift"] * spike_level

# Calculate 20-period SMA of 'High'
vix["High_SMA_20"] = vix["High"].rolling(window=20).mean()

# Determine if 'High' exceeds the spike level (indicates a spike)
vix["Spike_SMA"] = vix["High"] >= vix["Spike_Level_SMA"]

# Calculate 50-period SMA of 'High' for trend analysis
vix["High_SMA_50"] = vix["High"].rolling(window=50).mean()

# =================================
# Exponential Moving Averages (EMA)
# =================================

# Calculate 10-period EMA of 'High'
vix["High_EMA_10"] = vix["High"].ewm(span=10, adjust=False).mean()

# Shift the 10-period EMA by 1 to compare with current 'High'
vix["High_EMA_10_Shift"] = vix["High_EMA_10"].shift(1)

# Calculate the spike level based on shifted EMA and spike multiplier
vix["Spike_Level_EMA"] = vix["High_EMA_10_Shift"] * spike_level

# Calculate 20-period EMA of 'High'
vix["High_EMA_20"] = vix["High"].ewm(span=20, adjust=False).mean()

# Determine if 'High' exceeds the spike level (indicates a spike)
vix["Spike_EMA"] = vix["High"] >= vix["Spike_Level_EMA"]

# Calculate 50-period EMA of 'High' for trend analysis
vix["High_EMA_50"] = vix["High"].ewm(span=50, adjust=False).mean()

# %% [markdown]
# For this exercise, we will use simple moving averages.

# %% [markdown]
# ### Spike Counts (Signals) By Year

# %% [markdown]
# To investigate the number of spike events (or signals) that we receive on a yearly basis, we can run the following:

# %%
# Create a new column for the year extracted from the date index
vix["Year"] = vix.index.year

# Group by year and the "Spike_SMA" column, then count occurrences
spike_count_SMA = vix.groupby(["Year", "Spike_SMA"]).size().unstack(fill_value=0)

display(spike_count_SMA)

# %% [markdown]
# And the plot to aid with visualization. Based on the plot, it seems as though volatility has increased since the early 2000's:

# %%
# Group by year and the "Spike_EMA" column, then count occurrences
spike_count_EMA = vix.groupby(["Year", "Spike_EMA"]).size().unstack(fill_value=0)

# Plotting
plt.figure(figsize=(10, 6))

# Bar positions
x = np.arange(len(spike_count_SMA[True].index))
width = 0.35

# Plot SMA bars
plt.bar(
    x - width / 2,
    spike_count_SMA[True].values,
    width,
    color="steelblue",
    label="Spike Counts Using SMA",
)

# Plot EMA bars
plt.bar(
    x + width / 2,
    spike_count_EMA[True].values,
    width,
    color="forestgreen",
    label="Spike Counts Using EMA",
)

# Set X axis
plt.xlabel("Year", fontsize=10)
plt.xticks(x, spike_count_SMA[True].index, rotation=30)
plt.xlim(x[0] - 2 * width, x[-1] + 2 * width)

# Set Y axis
y_tick_spacing = 2  # Specify the interval for y-axis ticks
plt.gca().yaxis.set_major_locator(MultipleLocator(y_tick_spacing))
plt.ylabel("Count")
plt.yticks()

# Set title, layout, grid, and legend
plt.title("Yearly Totals Of Spike Counts")
plt.tight_layout()
plt.grid(True, linestyle="--", alpha=0.7)
plt.legend()

# Display plot
plt.show()


# %% [markdown]
# ### Spike Counts (Signals) Plots By Year

# %% [markdown]
# Here's the function that plots the VIX daily high and low, the 10, 20, and 50 day SMAs, and the spikes (signals) for a given range of years. The plots for 1990 - 2019 are exported as images (linked below), and the plots for 2020 - Present are displayed directly:

# %%
def vix_plot(
    start_year, end_year, x_tick_spacing, export_plot=False, display_plot=True
):
    # Start and end dates
    start_date = start_year + "-01-01"
    end_date = end_year + "-12-31"

    # Create temporary dataframe for the specified date range
    vix_temp = vix[(vix.index >= start_date) & (vix.index <= end_date)]

    # Plotting
    plt.figure(figsize=(10, 6))

    # Plot data
    plt.plot(
        vix_temp.index,
        vix_temp["High"],
        label="High",
        linestyle="-",
        color="steelblue",
        linewidth=1,
    )
    plt.plot(
        vix_temp.index,
        vix_temp["Low"],
        label="Low",
        linestyle="-",
        color="brown",
        linewidth=1,
    )
    plt.plot(
        vix_temp.index,
        vix_temp["High_SMA_10"],
        label="10 Day High SMA",
        linestyle="-",
        color="red",
        linewidth=1,
    )
    plt.plot(
        vix_temp.index,
        vix_temp["High_SMA_20"],
        label="20 Day High SMA",
        linestyle="-",
        color="orange",
        linewidth=1,
    )
    plt.plot(
        vix_temp.index,
        vix_temp["High_SMA_50"],
        label="50 Day High SMA",
        linestyle="-",
        color="green",
        linewidth=1,
    )
    plt.scatter(
        vix_temp[vix_temp["Spike_SMA"] == True].index,
        vix_temp[vix_temp["Spike_SMA"] == True]["High"],
        label="Spike (High > 1.25 * 10 Day High SMA)",
        linestyle="-",
        color="black",
        s=20,
    )

    # Set X axis
    plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=x_tick_spacing))
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.xlabel("Date")
    plt.xticks(rotation=30)

    # Set Y axis
    y_tick_spacing = 5  # Specify the interval for y-axis ticks
    plt.gca().yaxis.set_major_locator(MultipleLocator(y_tick_spacing))
    plt.ylabel("VIX")
    plt.yticks()

    # Set title, layout, grid, and legend
    plt.title(f"CBOE Volatility Index (VIX), {start_year} - {end_year}")
    plt.tight_layout()
    plt.grid(True, linestyle="--", alpha=0.7)
    plt.legend()

    # Save figure and display plot
    if export_plot:
        plt.savefig(
            f"09_VIX_SMA_Spike_{start_year}_{end_year}.png",
            dpi=300,
            bbox_inches="tight",
        )
    if display_plot:
        plt.show()
    else:
        plt.close()


# %%
for year in range(1990, 2020):
    vix_plot(
        str(year), str(year), x_tick_spacing=1, export_plot=True, display_plot=False
    )

# %% [markdown]
# [Spike/Signals, 1990](09_VIX_SMA_Spike_1990_1990.png)</br>
# [Spike/Signals, 1991](09_VIX_SMA_Spike_1991_1991.png)</br>
# [Spike/Signals, 1992](09_VIX_SMA_Spike_1992_1992.png)</br>
# [Spike/Signals, 1993](09_VIX_SMA_Spike_1993_1993.png)</br>
# [Spike/Signals, 1994](09_VIX_SMA_Spike_1994_1994.png)</br>
# [Spike/Signals, 1995](09_VIX_SMA_Spike_1995_1995.png)</br>
# [Spike/Signals, 1996](09_VIX_SMA_Spike_1996_1996.png)</br>
# [Spike/Signals, 1997](09_VIX_SMA_Spike_1997_1997.png)</br>
# [Spike/Signals, 1998](09_VIX_SMA_Spike_1998_1998.png)</br>
# [Spike/Signals, 1999](09_VIX_SMA_Spike_1999_1999.png)</br>
# [Spike/Signals, 2000](09_VIX_SMA_Spike_2000_2000.png)</br>
# [Spike/Signals, 2001](09_VIX_SMA_Spike_2001_2001.png)</br>
# [Spike/Signals, 2002](09_VIX_SMA_Spike_2002_2002.png)</br>
# [Spike/Signals, 2003](09_VIX_SMA_Spike_2003_2003.png)</br>
# [Spike/Signals, 2004](09_VIX_SMA_Spike_2004_2004.png)</br>
# [Spike/Signals, 2005](09_VIX_SMA_Spike_2005_2005.png)</br>
# [Spike/Signals, 2006](09_VIX_SMA_Spike_2006_2006.png)</br>
# [Spike/Signals, 2007](09_VIX_SMA_Spike_2007_2007.png)</br>
# [Spike/Signals, 2008](09_VIX_SMA_Spike_2008_2008.png)</br>
# [Spike/Signals, 2009](09_VIX_SMA_Spike_2009_2009.png)</br>
# [Spike/Signals, 2010](09_VIX_SMA_Spike_2010_2010.png)</br>
# [Spike/Signals, 2011](09_VIX_SMA_Spike_2011_2011.png)</br>
# [Spike/Signals, 2012](09_VIX_SMA_Spike_2012_2012.png)</br>
# [Spike/Signals, 2013](09_VIX_SMA_Spike_2013_2013.png)</br>
# [Spike/Signals, 2014](09_VIX_SMA_Spike_2014_2014.png)</br>
# [Spike/Signals, 2015](09_VIX_SMA_Spike_2015_2015.png)</br>
# [Spike/Signals, 2016](09_VIX_SMA_Spike_2016_2016.png)</br>
# [Spike/Signals, 2017](09_VIX_SMA_Spike_2017_2017.png)</br>
# [Spike/Signals, 2018](09_VIX_SMA_Spike_2018_2018.png)</br>
# [Spike/Signals, 2019](09_VIX_SMA_Spike_2019_2019.png)

# %% [markdown]
# #### 2020

# %%
vix_plot("2020", "2020", x_tick_spacing=1)

# %% [markdown]
# #### 2021

# %%
vix_plot("2021", "2021", x_tick_spacing=1)

# %% [markdown]
# #### 2022

# %%
vix_plot("2022", "2022", x_tick_spacing=1)

# %% [markdown]
# #### 2023

# %%
vix_plot("2023", "2023", x_tick_spacing=1)

# %% [markdown]
# #### 2024

# %%
vix_plot("2024", "2024", x_tick_spacing=1)

# %% [markdown]
# #### 2025

# %%
vix_plot("2025", "2025", x_tick_spacing=1)

# %% [markdown]
# #### 2026

# %%
vix_plot("2026", "2026", x_tick_spacing=1)

# %% [markdown]
# For comparison with the VVIX plot for 2025 - Present:

# %%
plot_time_series(
    df=vvix,
    plot_start_date="2025-01-01",
    plot_end_date=None,
    plot_columns=["High", "Low"],
    title="CBOE VVIX, 2025 - Present",
    x_label="Date",
    x_format="Month",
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
# ### Spike Counts (Signals) Plots By Decade

# %% [markdown]
# And here are the plots for the signals generated over the past 3 decades:

# %% [markdown]
# #### 1990 - 1994

# %%
vix_plot("1990", "1994", x_tick_spacing=2)

# %% [markdown]
# #### 1995 - 1999

# %%
vix_plot("1995", "1999", x_tick_spacing=2)

# %% [markdown]
# #### 2000 - 2004

# %%
vix_plot("2000", "2004", x_tick_spacing=2)

# %% [markdown]
# #### 2005 - 2009

# %%
vix_plot("2005", "2009", x_tick_spacing=2)

# %% [markdown]
# #### 2010 - 2014

# %%
vix_plot("2010", "2014", x_tick_spacing=2)

# %% [markdown]
# #### 2015 - 2019

# %%
vix_plot("2015", "2019", x_tick_spacing=2)

# %% [markdown]
# #### 2020 - 2024

# %%
vix_plot("2020", "2024", x_tick_spacing=2)

# %% [markdown]
# #### 2025 - Present

# %%
vix_plot("2025", "2029", x_tick_spacing=1)

# %% [markdown]
# ## References

# %% [markdown]
# 1. https://www.cboe.com/tradable_products/vix/
# 2. https://github.com/ranaroussi/yfinance
