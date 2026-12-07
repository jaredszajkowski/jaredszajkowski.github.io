---
title: "Investigating A VIX Trading Signal, Part 1: VIX And VVIX"
description: A brief look at finding a trading signal based on moving averages of the VIX.
summary: A brief look at finding a trading signal based on moving averages of the VIX.
slug: investigating-a-vix-trading-signal-part-1-vix-and-vvix
date: 2025-03-01 00:00:01+0000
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

## Post Updates

Update 11/20/2026: Added the VIX/VVIX ratio and Time Between Levels sections.

## Introduction

From the [CBOE VIX website](https://www.cboe.com/tradable_products/vix/):

> "Cboe Global Markets revolutionized investing with the creation of the Cboe Volatility Index® (VIX® Index), the first benchmark index to measure the market’s expectation of future volatility. The VIX Index is based on options of the S&P 500® Index, considered the leading indicator of the broad U.S. stock market. The VIX Index is recognized as the world’s premier gauge of U.S. equity market volatility."

In this tutorial, we will investigate finding a signal to use as a basis to trade the VIX. Since this post was first published, I have added a look at the ratio of the VIX to the VVIX and an analysis of the time it takes for the VIX to move between levels.

## VIX Data

I don't have access to data for the VIX through [Nasdaq Data Link](https://www.nasdaq.com/nasdaq-data-link) or any other data source, but for our purposes Yahoo Finance is sufficient. Using the [yfinance](https://pypi.org/project/yfinance/) python module, we can pull what we need and quicky dump it to excel to retain it for future use.

## Python Imports


```python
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
```


```python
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
```

## Python Functions

Here are the functions needed for this project:

* [df_info](/posts/reusable-extensible-python-functions-financial-data-analysis/#df_info): A simple function to display the information about a DataFrame and the first five rows and last five rows.
* [load_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#load_data): Load data from a CSV, Excel, or Pickle file into a pandas DataFrame.
* [pandas_set_decimal_places](/posts/reusable-extensible-python-functions-financial-data-analysis/#pandas_set_decimal_places): Set the number of decimal places displayed for floating-point numbers in pandas.
* [plot_stats](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_stats): Generate a scatter plot for the mean OHLC prices.
* [plot_time_series](/posts/reusable-extensible-python-functions-financial-data-analysis/#plot_time_series): Plot the time series data from a DataFrame for a specified date range and columns.
* [yf_pull_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#yf_pull_data): Download daily price data from Yahoo Finance and export it.


```python
from df_info import df_info
from load_data import load_data
from pandas_set_decimal_places import pandas_set_decimal_places
from plot_stats import plot_stats
from plot_time_series import plot_time_series
from yf_pull_data import yf_pull_data
```

## Data Overview (VIX)

### Acquire CBOE Volatility Index (VIX) Data

First, let's get the data:


```python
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
      <th>2026-12-03</th>
      <td>18.459999</td>
      <td>21.870001</td>
      <td>18.059999</td>
      <td>18.610001</td>
      <td>0</td>
    </tr>
  </tbody>
</table>
</div>


    Yahoo Finance data complete for ^VIX
    --------------------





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
      <td>17.240000</td>
      <td>17.240000</td>
      <td>17.240000</td>
      <td>17.240000</td>
      <td>0</td>
    </tr>
    <tr>
      <th>1990-01-03</th>
      <td>18.190001</td>
      <td>18.190001</td>
      <td>18.190001</td>
      <td>18.190001</td>
      <td>0</td>
    </tr>
    <tr>
      <th>1990-01-04</th>
      <td>19.219999</td>
      <td>19.219999</td>
      <td>19.219999</td>
      <td>19.219999</td>
      <td>0</td>
    </tr>
    <tr>
      <th>1990-01-05</th>
      <td>20.110001</td>
      <td>20.110001</td>
      <td>20.110001</td>
      <td>20.110001</td>
      <td>0</td>
    </tr>
    <tr>
      <th>1990-01-08</th>
      <td>20.260000</td>
      <td>20.260000</td>
      <td>20.260000</td>
      <td>20.260000</td>
      <td>0</td>
    </tr>
    <tr>
      <th>...</th>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
    </tr>
    <tr>
      <th>2026-11-27</th>
      <td>23.809999</td>
      <td>27.520000</td>
      <td>23.809999</td>
      <td>24.889999</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-11-30</th>
      <td>21.959999</td>
      <td>24.080000</td>
      <td>21.490000</td>
      <td>23.260000</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-12-01</th>
      <td>19.260000</td>
      <td>21.410000</td>
      <td>19.100000</td>
      <td>21.370001</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>18.379999</td>
      <td>19.930000</td>
      <td>18.190001</td>
      <td>19.860001</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>18.459999</td>
      <td>21.870001</td>
      <td>18.059999</td>
      <td>18.610001</td>
      <td>0</td>
    </tr>
  </tbody>
</table>
<p>9302 rows × 5 columns</p>
</div>



### Load Data - VIX

Now that we have the data, let's load it up and take a look:


```python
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
```

### DataFrame Info - VIX

Now, running `df_info` gives us the following:


```python
df_info(vix)
```

    The columns, shape, and data types are:
    <class 'pandas.DataFrame'>
    DatetimeIndex: 9302 entries, 1990-01-02 to 2026-12-03
    Data columns (total 4 columns):
     #   Column  Non-Null Count  Dtype  
    ---  ------  --------------  -----  
     0   Close   9302 non-null   float64
     1   High    9302 non-null   float64
     2   Low     9302 non-null   float64
     3   Open    9302 non-null   float64
    dtypes: float64(4)
    memory usage: 363.4 KB
    None
    The first 5 rows are:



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
    </tr>
    <tr>
      <th>Date</th>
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
    </tr>
    <tr>
      <th>1990-01-03</th>
      <td>18.19</td>
      <td>18.19</td>
      <td>18.19</td>
      <td>18.19</td>
    </tr>
    <tr>
      <th>1990-01-04</th>
      <td>19.22</td>
      <td>19.22</td>
      <td>19.22</td>
      <td>19.22</td>
    </tr>
    <tr>
      <th>1990-01-05</th>
      <td>20.11</td>
      <td>20.11</td>
      <td>20.11</td>
      <td>20.11</td>
    </tr>
    <tr>
      <th>1990-01-08</th>
      <td>20.26</td>
      <td>20.26</td>
      <td>20.26</td>
      <td>20.26</td>
    </tr>
  </tbody>
</table>
</div>


    The last 5 rows are:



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
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2026-11-27</th>
      <td>23.81</td>
      <td>27.52</td>
      <td>23.81</td>
      <td>24.89</td>
    </tr>
    <tr>
      <th>2026-11-30</th>
      <td>21.96</td>
      <td>24.08</td>
      <td>21.49</td>
      <td>23.26</td>
    </tr>
    <tr>
      <th>2026-12-01</th>
      <td>19.26</td>
      <td>21.41</td>
      <td>19.10</td>
      <td>21.37</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>18.38</td>
      <td>19.93</td>
      <td>18.19</td>
      <td>19.86</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>18.46</td>
      <td>21.87</td>
      <td>18.06</td>
      <td>18.61</td>
    </tr>
  </tbody>
</table>
</div>


### Statistics - VIX

Some interesting statistics jump out at us when we look at the mean, standard deviation, minimum, and maximum values for the full dataset:


```python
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
      <th>Close</th>
      <th>High</th>
      <th>Low</th>
      <th>Open</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>count</th>
      <td>9302.00</td>
      <td>9302.00</td>
      <td>9302.00</td>
      <td>9302.00</td>
    </tr>
    <tr>
      <th>mean</th>
      <td>19.43</td>
      <td>20.36</td>
      <td>18.76</td>
      <td>19.53</td>
    </tr>
    <tr>
      <th>std</th>
      <td>7.71</td>
      <td>8.27</td>
      <td>7.27</td>
      <td>7.78</td>
    </tr>
    <tr>
      <th>min</th>
      <td>9.14</td>
      <td>9.31</td>
      <td>8.56</td>
      <td>9.01</td>
    </tr>
    <tr>
      <th>25%</th>
      <td>14.01</td>
      <td>14.68</td>
      <td>13.54</td>
      <td>14.05</td>
    </tr>
    <tr>
      <th>50%</th>
      <td>17.59</td>
      <td>18.33</td>
      <td>16.99</td>
      <td>17.65</td>
    </tr>
    <tr>
      <th>75%</th>
      <td>22.68</td>
      <td>23.69</td>
      <td>22.00</td>
      <td>22.86</td>
    </tr>
    <tr>
      <th>max</th>
      <td>82.69</td>
      <td>89.53</td>
      <td>72.76</td>
      <td>82.69</td>
    </tr>
    <tr>
      <th>mean + -1 std</th>
      <td>11.72</td>
      <td>12.09</td>
      <td>11.49</td>
      <td>11.75</td>
    </tr>
    <tr>
      <th>mean + 0 std</th>
      <td>19.43</td>
      <td>20.36</td>
      <td>18.76</td>
      <td>19.53</td>
    </tr>
    <tr>
      <th>mean + 1 std</th>
      <td>27.15</td>
      <td>28.63</td>
      <td>26.02</td>
      <td>27.31</td>
    </tr>
    <tr>
      <th>mean + 2 std</th>
      <td>34.86</td>
      <td>36.89</td>
      <td>33.29</td>
      <td>35.10</td>
    </tr>
    <tr>
      <th>mean + 3 std</th>
      <td>42.57</td>
      <td>45.16</td>
      <td>40.55</td>
      <td>42.88</td>
    </tr>
    <tr>
      <th>mean + 4 std</th>
      <td>50.28</td>
      <td>53.42</td>
      <td>47.82</td>
      <td>50.66</td>
    </tr>
    <tr>
      <th>mean + 5 std</th>
      <td>57.99</td>
      <td>61.69</td>
      <td>55.09</td>
      <td>58.44</td>
    </tr>
  </tbody>
</table>
</div>


We can also run the statistics individually for each year:


```python
# Group by year and calculate mean and std for OHLC
vix_stats_by_year = vix.groupby(vix.index.year)[["Open", "High", "Low", "Close"]].agg(["mean", "std" ,"min", "max"])

# Flatten the column MultiIndex
vix_stats_by_year.columns = ['_'.join(col).strip() for col in vix_stats_by_year.columns.values]
vix_stats_by_year.index.name = "Year"

display(vix_stats_by_year)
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
      <th>Open_mean</th>
      <th>Open_std</th>
      <th>Open_min</th>
      <th>Open_max</th>
      <th>High_mean</th>
      <th>High_std</th>
      <th>High_min</th>
      <th>High_max</th>
      <th>Low_mean</th>
      <th>Low_std</th>
      <th>Low_min</th>
      <th>Low_max</th>
      <th>Close_mean</th>
      <th>Close_std</th>
      <th>Close_min</th>
      <th>Close_max</th>
    </tr>
    <tr>
      <th>Year</th>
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
      <th>1990</th>
      <td>23.06</td>
      <td>4.74</td>
      <td>14.72</td>
      <td>36.47</td>
      <td>23.06</td>
      <td>4.74</td>
      <td>14.72</td>
      <td>36.47</td>
      <td>23.06</td>
      <td>4.74</td>
      <td>14.72</td>
      <td>36.47</td>
      <td>23.06</td>
      <td>4.74</td>
      <td>14.72</td>
      <td>36.47</td>
    </tr>
    <tr>
      <th>1991</th>
      <td>18.38</td>
      <td>3.68</td>
      <td>13.95</td>
      <td>36.20</td>
      <td>18.38</td>
      <td>3.68</td>
      <td>13.95</td>
      <td>36.20</td>
      <td>18.38</td>
      <td>3.68</td>
      <td>13.95</td>
      <td>36.20</td>
      <td>18.38</td>
      <td>3.68</td>
      <td>13.95</td>
      <td>36.20</td>
    </tr>
    <tr>
      <th>1992</th>
      <td>15.23</td>
      <td>2.26</td>
      <td>10.29</td>
      <td>20.67</td>
      <td>16.03</td>
      <td>2.19</td>
      <td>11.90</td>
      <td>25.13</td>
      <td>14.85</td>
      <td>2.14</td>
      <td>10.29</td>
      <td>19.67</td>
      <td>15.45</td>
      <td>2.12</td>
      <td>11.51</td>
      <td>21.02</td>
    </tr>
    <tr>
      <th>1993</th>
      <td>12.70</td>
      <td>1.37</td>
      <td>9.18</td>
      <td>16.20</td>
      <td>13.34</td>
      <td>1.40</td>
      <td>9.55</td>
      <td>18.31</td>
      <td>12.25</td>
      <td>1.28</td>
      <td>8.89</td>
      <td>15.77</td>
      <td>12.69</td>
      <td>1.33</td>
      <td>9.31</td>
      <td>17.30</td>
    </tr>
    <tr>
      <th>1994</th>
      <td>13.79</td>
      <td>2.06</td>
      <td>9.86</td>
      <td>23.61</td>
      <td>14.58</td>
      <td>2.28</td>
      <td>10.31</td>
      <td>28.30</td>
      <td>13.38</td>
      <td>1.99</td>
      <td>9.59</td>
      <td>23.61</td>
      <td>13.93</td>
      <td>2.07</td>
      <td>9.94</td>
      <td>23.87</td>
    </tr>
    <tr>
      <th>1995</th>
      <td>12.27</td>
      <td>1.03</td>
      <td>10.29</td>
      <td>15.79</td>
      <td>12.93</td>
      <td>1.07</td>
      <td>10.95</td>
      <td>16.99</td>
      <td>11.96</td>
      <td>0.98</td>
      <td>10.06</td>
      <td>14.97</td>
      <td>12.39</td>
      <td>0.97</td>
      <td>10.36</td>
      <td>15.74</td>
    </tr>
    <tr>
      <th>1996</th>
      <td>16.31</td>
      <td>1.92</td>
      <td>11.24</td>
      <td>23.90</td>
      <td>16.99</td>
      <td>2.12</td>
      <td>12.29</td>
      <td>27.05</td>
      <td>15.94</td>
      <td>1.82</td>
      <td>11.11</td>
      <td>21.43</td>
      <td>16.44</td>
      <td>1.94</td>
      <td>12.00</td>
      <td>21.99</td>
    </tr>
    <tr>
      <th>1997</th>
      <td>22.43</td>
      <td>4.33</td>
      <td>16.67</td>
      <td>45.69</td>
      <td>23.11</td>
      <td>4.56</td>
      <td>18.02</td>
      <td>48.64</td>
      <td>21.85</td>
      <td>3.98</td>
      <td>16.36</td>
      <td>36.43</td>
      <td>22.38</td>
      <td>4.14</td>
      <td>17.09</td>
      <td>38.20</td>
    </tr>
    <tr>
      <th>1998</th>
      <td>25.68</td>
      <td>6.96</td>
      <td>16.42</td>
      <td>47.95</td>
      <td>26.61</td>
      <td>7.36</td>
      <td>16.50</td>
      <td>49.53</td>
      <td>24.89</td>
      <td>6.58</td>
      <td>16.10</td>
      <td>45.58</td>
      <td>25.60</td>
      <td>6.86</td>
      <td>16.23</td>
      <td>45.74</td>
    </tr>
    <tr>
      <th>1999</th>
      <td>24.39</td>
      <td>2.90</td>
      <td>18.05</td>
      <td>32.62</td>
      <td>25.20</td>
      <td>3.01</td>
      <td>18.48</td>
      <td>33.66</td>
      <td>23.75</td>
      <td>2.76</td>
      <td>17.07</td>
      <td>31.13</td>
      <td>24.37</td>
      <td>2.88</td>
      <td>17.42</td>
      <td>32.98</td>
    </tr>
    <tr>
      <th>2000</th>
      <td>23.41</td>
      <td>3.43</td>
      <td>16.81</td>
      <td>33.70</td>
      <td>24.10</td>
      <td>3.66</td>
      <td>17.06</td>
      <td>34.31</td>
      <td>22.75</td>
      <td>3.19</td>
      <td>16.28</td>
      <td>30.56</td>
      <td>23.32</td>
      <td>3.41</td>
      <td>16.53</td>
      <td>33.49</td>
    </tr>
    <tr>
      <th>2001</th>
      <td>26.04</td>
      <td>4.98</td>
      <td>19.21</td>
      <td>48.93</td>
      <td>26.64</td>
      <td>5.19</td>
      <td>19.37</td>
      <td>49.35</td>
      <td>25.22</td>
      <td>4.61</td>
      <td>18.74</td>
      <td>42.66</td>
      <td>25.75</td>
      <td>4.78</td>
      <td>18.76</td>
      <td>43.74</td>
    </tr>
    <tr>
      <th>2002</th>
      <td>27.53</td>
      <td>7.03</td>
      <td>17.23</td>
      <td>48.17</td>
      <td>28.28</td>
      <td>7.25</td>
      <td>17.51</td>
      <td>48.46</td>
      <td>26.60</td>
      <td>6.64</td>
      <td>17.02</td>
      <td>42.05</td>
      <td>27.29</td>
      <td>6.91</td>
      <td>17.40</td>
      <td>45.08</td>
    </tr>
    <tr>
      <th>2003</th>
      <td>22.21</td>
      <td>5.31</td>
      <td>15.59</td>
      <td>35.21</td>
      <td>22.61</td>
      <td>5.35</td>
      <td>16.19</td>
      <td>35.66</td>
      <td>21.64</td>
      <td>5.18</td>
      <td>14.66</td>
      <td>33.99</td>
      <td>21.98</td>
      <td>5.24</td>
      <td>15.58</td>
      <td>34.69</td>
    </tr>
    <tr>
      <th>2004</th>
      <td>15.59</td>
      <td>1.93</td>
      <td>11.41</td>
      <td>21.06</td>
      <td>16.05</td>
      <td>2.02</td>
      <td>11.64</td>
      <td>22.67</td>
      <td>15.05</td>
      <td>1.79</td>
      <td>11.14</td>
      <td>20.61</td>
      <td>15.48</td>
      <td>1.92</td>
      <td>11.23</td>
      <td>21.58</td>
    </tr>
    <tr>
      <th>2005</th>
      <td>12.84</td>
      <td>1.44</td>
      <td>10.23</td>
      <td>18.33</td>
      <td>13.28</td>
      <td>1.59</td>
      <td>10.48</td>
      <td>18.59</td>
      <td>12.39</td>
      <td>1.32</td>
      <td>9.88</td>
      <td>16.41</td>
      <td>12.81</td>
      <td>1.47</td>
      <td>10.23</td>
      <td>17.74</td>
    </tr>
    <tr>
      <th>2006</th>
      <td>12.90</td>
      <td>2.18</td>
      <td>9.68</td>
      <td>23.45</td>
      <td>13.33</td>
      <td>2.46</td>
      <td>10.06</td>
      <td>23.81</td>
      <td>12.38</td>
      <td>1.96</td>
      <td>9.39</td>
      <td>21.45</td>
      <td>12.81</td>
      <td>2.25</td>
      <td>9.90</td>
      <td>23.81</td>
    </tr>
    <tr>
      <th>2007</th>
      <td>17.59</td>
      <td>5.36</td>
      <td>9.99</td>
      <td>32.68</td>
      <td>18.44</td>
      <td>5.76</td>
      <td>10.26</td>
      <td>37.50</td>
      <td>16.75</td>
      <td>4.95</td>
      <td>9.70</td>
      <td>30.44</td>
      <td>17.54</td>
      <td>5.36</td>
      <td>9.89</td>
      <td>31.09</td>
    </tr>
    <tr>
      <th>2008</th>
      <td>32.83</td>
      <td>16.41</td>
      <td>16.30</td>
      <td>80.74</td>
      <td>34.57</td>
      <td>17.83</td>
      <td>17.84</td>
      <td>89.53</td>
      <td>30.96</td>
      <td>14.96</td>
      <td>15.82</td>
      <td>72.76</td>
      <td>32.69</td>
      <td>16.38</td>
      <td>16.30</td>
      <td>80.86</td>
    </tr>
    <tr>
      <th>2009</th>
      <td>31.75</td>
      <td>9.20</td>
      <td>19.54</td>
      <td>52.65</td>
      <td>32.78</td>
      <td>9.61</td>
      <td>19.67</td>
      <td>57.36</td>
      <td>30.50</td>
      <td>8.63</td>
      <td>19.25</td>
      <td>49.27</td>
      <td>31.48</td>
      <td>9.08</td>
      <td>19.47</td>
      <td>56.65</td>
    </tr>
    <tr>
      <th>2010</th>
      <td>22.73</td>
      <td>5.29</td>
      <td>15.44</td>
      <td>47.66</td>
      <td>23.69</td>
      <td>5.82</td>
      <td>16.00</td>
      <td>48.20</td>
      <td>21.69</td>
      <td>4.61</td>
      <td>15.23</td>
      <td>40.30</td>
      <td>22.55</td>
      <td>5.27</td>
      <td>15.45</td>
      <td>45.79</td>
    </tr>
    <tr>
      <th>2011</th>
      <td>24.27</td>
      <td>8.17</td>
      <td>14.31</td>
      <td>46.18</td>
      <td>25.40</td>
      <td>8.78</td>
      <td>14.99</td>
      <td>48.00</td>
      <td>23.15</td>
      <td>7.59</td>
      <td>14.27</td>
      <td>41.51</td>
      <td>24.20</td>
      <td>8.14</td>
      <td>14.62</td>
      <td>48.00</td>
    </tr>
    <tr>
      <th>2012</th>
      <td>17.93</td>
      <td>2.60</td>
      <td>13.68</td>
      <td>26.35</td>
      <td>18.59</td>
      <td>2.72</td>
      <td>14.08</td>
      <td>27.73</td>
      <td>17.21</td>
      <td>2.37</td>
      <td>13.30</td>
      <td>25.72</td>
      <td>17.80</td>
      <td>2.54</td>
      <td>13.45</td>
      <td>26.66</td>
    </tr>
    <tr>
      <th>2013</th>
      <td>14.29</td>
      <td>1.67</td>
      <td>11.52</td>
      <td>20.87</td>
      <td>14.82</td>
      <td>1.88</td>
      <td>11.75</td>
      <td>21.91</td>
      <td>13.80</td>
      <td>1.51</td>
      <td>11.05</td>
      <td>19.04</td>
      <td>14.23</td>
      <td>1.74</td>
      <td>11.30</td>
      <td>20.49</td>
    </tr>
    <tr>
      <th>2014</th>
      <td>14.23</td>
      <td>2.65</td>
      <td>10.40</td>
      <td>29.26</td>
      <td>14.95</td>
      <td>3.02</td>
      <td>10.76</td>
      <td>31.06</td>
      <td>13.61</td>
      <td>2.21</td>
      <td>10.28</td>
      <td>24.64</td>
      <td>14.17</td>
      <td>2.62</td>
      <td>10.32</td>
      <td>25.27</td>
    </tr>
    <tr>
      <th>2015</th>
      <td>16.71</td>
      <td>3.99</td>
      <td>11.77</td>
      <td>31.91</td>
      <td>17.79</td>
      <td>5.03</td>
      <td>12.22</td>
      <td>53.29</td>
      <td>15.85</td>
      <td>3.65</td>
      <td>10.88</td>
      <td>29.91</td>
      <td>16.67</td>
      <td>4.34</td>
      <td>11.95</td>
      <td>40.74</td>
    </tr>
    <tr>
      <th>2016</th>
      <td>16.01</td>
      <td>4.05</td>
      <td>11.32</td>
      <td>29.01</td>
      <td>16.85</td>
      <td>4.40</td>
      <td>11.49</td>
      <td>32.09</td>
      <td>15.16</td>
      <td>3.66</td>
      <td>10.93</td>
      <td>26.67</td>
      <td>15.83</td>
      <td>3.97</td>
      <td>11.27</td>
      <td>28.14</td>
    </tr>
    <tr>
      <th>2017</th>
      <td>11.14</td>
      <td>1.34</td>
      <td>9.23</td>
      <td>16.19</td>
      <td>11.72</td>
      <td>1.54</td>
      <td>9.52</td>
      <td>17.28</td>
      <td>10.64</td>
      <td>1.16</td>
      <td>8.56</td>
      <td>14.97</td>
      <td>11.09</td>
      <td>1.36</td>
      <td>9.14</td>
      <td>16.04</td>
    </tr>
    <tr>
      <th>2018</th>
      <td>16.63</td>
      <td>5.01</td>
      <td>9.01</td>
      <td>37.32</td>
      <td>18.03</td>
      <td>6.12</td>
      <td>9.31</td>
      <td>50.30</td>
      <td>15.53</td>
      <td>4.25</td>
      <td>8.92</td>
      <td>29.66</td>
      <td>16.64</td>
      <td>5.09</td>
      <td>9.15</td>
      <td>37.32</td>
    </tr>
    <tr>
      <th>2019</th>
      <td>15.57</td>
      <td>2.74</td>
      <td>11.55</td>
      <td>27.54</td>
      <td>16.41</td>
      <td>3.06</td>
      <td>11.79</td>
      <td>28.53</td>
      <td>14.76</td>
      <td>2.38</td>
      <td>11.03</td>
      <td>24.05</td>
      <td>15.39</td>
      <td>2.61</td>
      <td>11.54</td>
      <td>25.45</td>
    </tr>
    <tr>
      <th>2020</th>
      <td>29.52</td>
      <td>12.45</td>
      <td>12.20</td>
      <td>82.69</td>
      <td>31.46</td>
      <td>13.89</td>
      <td>12.42</td>
      <td>85.47</td>
      <td>27.50</td>
      <td>10.85</td>
      <td>11.75</td>
      <td>70.37</td>
      <td>29.25</td>
      <td>12.34</td>
      <td>12.10</td>
      <td>82.69</td>
    </tr>
    <tr>
      <th>2021</th>
      <td>19.83</td>
      <td>3.47</td>
      <td>15.02</td>
      <td>35.16</td>
      <td>21.12</td>
      <td>4.22</td>
      <td>15.54</td>
      <td>37.51</td>
      <td>18.65</td>
      <td>2.93</td>
      <td>14.10</td>
      <td>29.24</td>
      <td>19.66</td>
      <td>3.62</td>
      <td>15.01</td>
      <td>37.21</td>
    </tr>
    <tr>
      <th>2022</th>
      <td>25.98</td>
      <td>4.30</td>
      <td>16.57</td>
      <td>37.50</td>
      <td>27.25</td>
      <td>4.59</td>
      <td>17.81</td>
      <td>38.94</td>
      <td>24.69</td>
      <td>3.91</td>
      <td>16.34</td>
      <td>33.11</td>
      <td>25.62</td>
      <td>4.22</td>
      <td>16.60</td>
      <td>36.45</td>
    </tr>
    <tr>
      <th>2023</th>
      <td>17.12</td>
      <td>3.17</td>
      <td>11.96</td>
      <td>27.77</td>
      <td>17.83</td>
      <td>3.58</td>
      <td>12.46</td>
      <td>30.81</td>
      <td>16.36</td>
      <td>2.89</td>
      <td>11.81</td>
      <td>24.00</td>
      <td>16.87</td>
      <td>3.14</td>
      <td>12.07</td>
      <td>26.52</td>
    </tr>
    <tr>
      <th>2024</th>
      <td>15.69</td>
      <td>3.14</td>
      <td>11.53</td>
      <td>33.71</td>
      <td>16.65</td>
      <td>4.73</td>
      <td>12.23</td>
      <td>65.73</td>
      <td>14.92</td>
      <td>2.58</td>
      <td>10.62</td>
      <td>24.02</td>
      <td>15.61</td>
      <td>3.36</td>
      <td>11.86</td>
      <td>38.57</td>
    </tr>
    <tr>
      <th>2025</th>
      <td>19.19</td>
      <td>5.57</td>
      <td>14.09</td>
      <td>60.13</td>
      <td>20.44</td>
      <td>6.74</td>
      <td>14.16</td>
      <td>60.13</td>
      <td>18.07</td>
      <td>4.22</td>
      <td>13.38</td>
      <td>38.58</td>
      <td>18.96</td>
      <td>5.32</td>
      <td>13.47</td>
      <td>52.33</td>
    </tr>
    <tr>
      <th>2026</th>
      <td>18.76</td>
      <td>3.75</td>
      <td>14.15</td>
      <td>35.12</td>
      <td>19.96</td>
      <td>4.52</td>
      <td>14.58</td>
      <td>40.03</td>
      <td>17.70</td>
      <td>3.07</td>
      <td>13.80</td>
      <td>29.33</td>
      <td>18.62</td>
      <td>3.79</td>
      <td>14.21</td>
      <td>35.89</td>
    </tr>
  </tbody>
</table>
</div>


It is interesting to see how much the mean OHLC values vary by year.

And finally, we can run the statistics individually for each month:


```python
# Group by month and calculate mean and std for OHLC
vix_stats_by_month = vix.groupby(vix.index.month)[["Open", "High", "Low", "Close"]].agg(["mean", "std", "min", "max"])

# Flatten the column MultiIndex
vix_stats_by_month.columns = ['_'.join(col).strip() for col in vix_stats_by_month.columns.values]
vix_stats_by_month.index.name = "Month"

display(vix_stats_by_month)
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
      <th>Open_mean</th>
      <th>Open_std</th>
      <th>Open_min</th>
      <th>Open_max</th>
      <th>High_mean</th>
      <th>High_std</th>
      <th>High_min</th>
      <th>High_max</th>
      <th>Low_mean</th>
      <th>Low_std</th>
      <th>Low_min</th>
      <th>Low_max</th>
      <th>Close_mean</th>
      <th>Close_std</th>
      <th>Close_min</th>
      <th>Close_max</th>
    </tr>
    <tr>
      <th>Month</th>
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
      <th>1</th>
      <td>19.26</td>
      <td>7.13</td>
      <td>9.01</td>
      <td>51.52</td>
      <td>20.05</td>
      <td>7.50</td>
      <td>9.31</td>
      <td>57.36</td>
      <td>18.52</td>
      <td>6.80</td>
      <td>8.92</td>
      <td>49.27</td>
      <td>19.14</td>
      <td>7.09</td>
      <td>9.15</td>
      <td>56.65</td>
    </tr>
    <tr>
      <th>2</th>
      <td>19.66</td>
      <td>7.12</td>
      <td>10.19</td>
      <td>52.50</td>
      <td>20.52</td>
      <td>7.55</td>
      <td>10.26</td>
      <td>53.16</td>
      <td>18.88</td>
      <td>6.72</td>
      <td>9.70</td>
      <td>48.97</td>
      <td>19.57</td>
      <td>7.04</td>
      <td>10.02</td>
      <td>52.62</td>
    </tr>
    <tr>
      <th>3</th>
      <td>20.63</td>
      <td>9.56</td>
      <td>10.59</td>
      <td>82.69</td>
      <td>21.57</td>
      <td>10.41</td>
      <td>11.24</td>
      <td>85.47</td>
      <td>19.65</td>
      <td>8.57</td>
      <td>10.53</td>
      <td>70.37</td>
      <td>20.50</td>
      <td>9.47</td>
      <td>10.74</td>
      <td>82.69</td>
    </tr>
    <tr>
      <th>4</th>
      <td>19.45</td>
      <td>7.39</td>
      <td>10.39</td>
      <td>60.13</td>
      <td>20.26</td>
      <td>7.84</td>
      <td>10.89</td>
      <td>60.59</td>
      <td>18.67</td>
      <td>6.80</td>
      <td>10.22</td>
      <td>52.76</td>
      <td>19.31</td>
      <td>7.19</td>
      <td>10.36</td>
      <td>57.06</td>
    </tr>
    <tr>
      <th>5</th>
      <td>18.57</td>
      <td>5.96</td>
      <td>9.75</td>
      <td>47.66</td>
      <td>19.36</td>
      <td>6.35</td>
      <td>10.14</td>
      <td>48.20</td>
      <td>17.87</td>
      <td>5.56</td>
      <td>9.56</td>
      <td>40.30</td>
      <td>18.47</td>
      <td>5.88</td>
      <td>9.77</td>
      <td>45.79</td>
    </tr>
    <tr>
      <th>6</th>
      <td>18.44</td>
      <td>5.68</td>
      <td>9.79</td>
      <td>44.09</td>
      <td>19.15</td>
      <td>5.95</td>
      <td>10.28</td>
      <td>44.44</td>
      <td>17.71</td>
      <td>5.33</td>
      <td>9.37</td>
      <td>34.97</td>
      <td>18.33</td>
      <td>5.61</td>
      <td>9.75</td>
      <td>40.79</td>
    </tr>
    <tr>
      <th>7</th>
      <td>17.81</td>
      <td>5.60</td>
      <td>9.18</td>
      <td>48.17</td>
      <td>18.53</td>
      <td>5.82</td>
      <td>9.52</td>
      <td>48.46</td>
      <td>17.19</td>
      <td>5.34</td>
      <td>8.84</td>
      <td>42.05</td>
      <td>17.74</td>
      <td>5.52</td>
      <td>9.36</td>
      <td>44.92</td>
    </tr>
    <tr>
      <th>8</th>
      <td>18.99</td>
      <td>6.61</td>
      <td>10.04</td>
      <td>45.34</td>
      <td>19.92</td>
      <td>7.32</td>
      <td>10.32</td>
      <td>65.73</td>
      <td>18.27</td>
      <td>6.26</td>
      <td>9.52</td>
      <td>41.77</td>
      <td>18.99</td>
      <td>6.74</td>
      <td>9.93</td>
      <td>48.00</td>
    </tr>
    <tr>
      <th>9</th>
      <td>20.24</td>
      <td>8.15</td>
      <td>9.59</td>
      <td>48.93</td>
      <td>21.07</td>
      <td>8.47</td>
      <td>9.83</td>
      <td>49.35</td>
      <td>19.49</td>
      <td>7.75</td>
      <td>9.36</td>
      <td>43.74</td>
      <td>20.16</td>
      <td>8.04</td>
      <td>9.51</td>
      <td>46.72</td>
    </tr>
    <tr>
      <th>10</th>
      <td>21.60</td>
      <td>10.05</td>
      <td>9.23</td>
      <td>79.13</td>
      <td>22.60</td>
      <td>10.85</td>
      <td>9.62</td>
      <td>89.53</td>
      <td>20.70</td>
      <td>9.30</td>
      <td>9.11</td>
      <td>67.80</td>
      <td>21.51</td>
      <td>10.02</td>
      <td>9.19</td>
      <td>80.06</td>
    </tr>
    <tr>
      <th>11</th>
      <td>20.41</td>
      <td>9.44</td>
      <td>9.31</td>
      <td>80.74</td>
      <td>21.21</td>
      <td>9.86</td>
      <td>9.74</td>
      <td>81.48</td>
      <td>19.57</td>
      <td>8.81</td>
      <td>8.56</td>
      <td>72.76</td>
      <td>20.25</td>
      <td>9.32</td>
      <td>9.14</td>
      <td>80.86</td>
    </tr>
    <tr>
      <th>12</th>
      <td>19.25</td>
      <td>8.15</td>
      <td>9.36</td>
      <td>66.68</td>
      <td>19.99</td>
      <td>8.41</td>
      <td>9.55</td>
      <td>68.60</td>
      <td>18.53</td>
      <td>7.77</td>
      <td>8.89</td>
      <td>62.31</td>
      <td>19.18</td>
      <td>8.05</td>
      <td>9.31</td>
      <td>68.51</td>
    </tr>
  </tbody>
</table>
</div>


### Deciles - VIX

Here are the levels for each decile, for the full dataset:


```python
vix_deciles = vix.quantile(np.arange(0, 1.1, 0.1))
display(vix_deciles)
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
      <th>Close</th>
      <th>High</th>
      <th>Low</th>
      <th>Open</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0.00</th>
      <td>9.14</td>
      <td>9.31</td>
      <td>8.56</td>
      <td>9.01</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>12.18</td>
      <td>12.68</td>
      <td>11.77</td>
      <td>12.19</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>13.35</td>
      <td>13.97</td>
      <td>12.94</td>
      <td>13.40</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>14.74</td>
      <td>15.43</td>
      <td>14.27</td>
      <td>14.86</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>16.15</td>
      <td>16.82</td>
      <td>15.64</td>
      <td>16.18</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>17.59</td>
      <td>18.33</td>
      <td>16.99</td>
      <td>17.65</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>19.43</td>
      <td>20.30</td>
      <td>18.82</td>
      <td>19.54</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>21.48</td>
      <td>22.47</td>
      <td>20.83</td>
      <td>21.61</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>24.17</td>
      <td>25.17</td>
      <td>23.30</td>
      <td>24.25</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>28.50</td>
      <td>29.82</td>
      <td>27.54</td>
      <td>28.67</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>82.69</td>
      <td>89.53</td>
      <td>72.76</td>
      <td>82.69</td>
    </tr>
  </tbody>
</table>
</div>


We can also run the deciles individually for each year:


```python
# Group by year for deciles
vix_deciles_by_year = vix.groupby(vix.index.year)[["Open", "High", "Low", "Close"]].quantile(np.arange(0, 1.1, 0.1))

with pd.option_context("display.max_rows", None):
    display(vix_deciles_by_year)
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
      <th></th>
      <th>Open</th>
      <th>High</th>
      <th>Low</th>
      <th>Close</th>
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
      <th rowspan="11" valign="top">1990</th>
      <th>0.00</th>
      <td>14.72</td>
      <td>14.72</td>
      <td>14.72</td>
      <td>14.72</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>17.18</td>
      <td>17.18</td>
      <td>17.18</td>
      <td>17.18</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>18.47</td>
      <td>18.47</td>
      <td>18.47</td>
      <td>18.47</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>20.08</td>
      <td>20.08</td>
      <td>20.08</td>
      <td>20.08</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>21.15</td>
      <td>21.15</td>
      <td>21.15</td>
      <td>21.15</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>22.57</td>
      <td>22.57</td>
      <td>22.57</td>
      <td>22.57</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>23.76</td>
      <td>23.76</td>
      <td>23.76</td>
      <td>23.76</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>25.37</td>
      <td>25.37</td>
      <td>25.37</td>
      <td>25.37</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>28.05</td>
      <td>28.05</td>
      <td>28.05</td>
      <td>28.05</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>29.88</td>
      <td>29.88</td>
      <td>29.88</td>
      <td>29.88</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>36.47</td>
      <td>36.47</td>
      <td>36.47</td>
      <td>36.47</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1991</th>
      <th>0.00</th>
      <td>13.95</td>
      <td>13.95</td>
      <td>13.95</td>
      <td>13.95</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>15.45</td>
      <td>15.45</td>
      <td>15.45</td>
      <td>15.45</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>15.78</td>
      <td>15.78</td>
      <td>15.78</td>
      <td>15.78</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>16.26</td>
      <td>16.26</td>
      <td>16.26</td>
      <td>16.26</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>16.78</td>
      <td>16.78</td>
      <td>16.78</td>
      <td>16.78</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>17.44</td>
      <td>17.44</td>
      <td>17.44</td>
      <td>17.44</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>17.81</td>
      <td>17.81</td>
      <td>17.81</td>
      <td>17.81</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>18.84</td>
      <td>18.84</td>
      <td>18.84</td>
      <td>18.84</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>20.39</td>
      <td>20.39</td>
      <td>20.39</td>
      <td>20.39</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>22.25</td>
      <td>22.25</td>
      <td>22.25</td>
      <td>22.25</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>36.20</td>
      <td>36.20</td>
      <td>36.20</td>
      <td>36.20</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1992</th>
      <th>0.00</th>
      <td>10.29</td>
      <td>11.90</td>
      <td>10.29</td>
      <td>11.51</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>12.30</td>
      <td>13.30</td>
      <td>12.14</td>
      <td>12.62</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>12.99</td>
      <td>13.93</td>
      <td>12.77</td>
      <td>13.48</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>13.87</td>
      <td>14.70</td>
      <td>13.50</td>
      <td>13.94</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>14.37</td>
      <td>15.28</td>
      <td>14.10</td>
      <td>14.63</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>15.36</td>
      <td>15.96</td>
      <td>14.87</td>
      <td>15.36</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>15.88</td>
      <td>16.69</td>
      <td>15.58</td>
      <td>16.24</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>16.43</td>
      <td>17.17</td>
      <td>16.10</td>
      <td>16.66</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>17.09</td>
      <td>17.75</td>
      <td>16.61</td>
      <td>17.20</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>18.23</td>
      <td>18.89</td>
      <td>17.55</td>
      <td>18.40</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>20.67</td>
      <td>25.13</td>
      <td>19.67</td>
      <td>21.02</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1993</th>
      <th>0.00</th>
      <td>9.18</td>
      <td>9.55</td>
      <td>8.89</td>
      <td>9.31</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.10</td>
      <td>11.72</td>
      <td>10.71</td>
      <td>11.21</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>11.61</td>
      <td>12.16</td>
      <td>11.22</td>
      <td>11.54</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>11.89</td>
      <td>12.41</td>
      <td>11.52</td>
      <td>11.88</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>12.23</td>
      <td>12.82</td>
      <td>11.79</td>
      <td>12.16</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>12.58</td>
      <td>13.18</td>
      <td>12.15</td>
      <td>12.43</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>13.04</td>
      <td>13.71</td>
      <td>12.50</td>
      <td>12.90</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>13.36</td>
      <td>14.11</td>
      <td>12.92</td>
      <td>13.36</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>13.77</td>
      <td>14.63</td>
      <td>13.35</td>
      <td>13.85</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>14.62</td>
      <td>15.07</td>
      <td>14.00</td>
      <td>14.51</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>16.20</td>
      <td>18.31</td>
      <td>15.77</td>
      <td>17.30</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1994</th>
      <th>0.00</th>
      <td>9.86</td>
      <td>10.31</td>
      <td>9.59</td>
      <td>9.94</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.43</td>
      <td>11.89</td>
      <td>11.14</td>
      <td>11.39</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>11.81</td>
      <td>12.44</td>
      <td>11.50</td>
      <td>11.89</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>12.48</td>
      <td>13.02</td>
      <td>11.86</td>
      <td>12.49</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>12.95</td>
      <td>13.73</td>
      <td>12.62</td>
      <td>13.10</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>13.54</td>
      <td>14.51</td>
      <td>13.14</td>
      <td>13.86</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>14.25</td>
      <td>15.17</td>
      <td>13.84</td>
      <td>14.49</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>15.00</td>
      <td>15.63</td>
      <td>14.40</td>
      <td>14.92</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>15.63</td>
      <td>16.62</td>
      <td>15.30</td>
      <td>15.98</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>16.43</td>
      <td>17.27</td>
      <td>16.02</td>
      <td>16.60</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>23.61</td>
      <td>28.30</td>
      <td>23.61</td>
      <td>23.87</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1995</th>
      <th>0.00</th>
      <td>10.29</td>
      <td>10.95</td>
      <td>10.06</td>
      <td>10.36</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.12</td>
      <td>11.71</td>
      <td>10.89</td>
      <td>11.25</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>11.37</td>
      <td>11.96</td>
      <td>11.10</td>
      <td>11.51</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>11.64</td>
      <td>12.25</td>
      <td>11.31</td>
      <td>11.74</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>11.89</td>
      <td>12.54</td>
      <td>11.61</td>
      <td>12.04</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>12.13</td>
      <td>12.80</td>
      <td>11.81</td>
      <td>12.30</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>12.34</td>
      <td>13.04</td>
      <td>12.11</td>
      <td>12.52</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>12.72</td>
      <td>13.35</td>
      <td>12.40</td>
      <td>12.81</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>13.11</td>
      <td>13.80</td>
      <td>12.79</td>
      <td>13.15</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>13.62</td>
      <td>14.37</td>
      <td>13.27</td>
      <td>13.65</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>15.79</td>
      <td>16.99</td>
      <td>14.97</td>
      <td>15.74</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1996</th>
      <th>0.00</th>
      <td>11.24</td>
      <td>12.29</td>
      <td>11.11</td>
      <td>12.00</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>13.97</td>
      <td>14.67</td>
      <td>13.64</td>
      <td>14.13</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>14.80</td>
      <td>15.46</td>
      <td>14.60</td>
      <td>14.97</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>15.43</td>
      <td>16.01</td>
      <td>14.99</td>
      <td>15.46</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>15.89</td>
      <td>16.37</td>
      <td>15.51</td>
      <td>15.94</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>16.29</td>
      <td>16.80</td>
      <td>15.93</td>
      <td>16.24</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>16.66</td>
      <td>17.16</td>
      <td>16.25</td>
      <td>16.78</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>16.99</td>
      <td>17.67</td>
      <td>16.73</td>
      <td>17.10</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>17.77</td>
      <td>18.64</td>
      <td>17.31</td>
      <td>17.93</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>18.69</td>
      <td>19.72</td>
      <td>18.28</td>
      <td>19.03</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>23.90</td>
      <td>27.05</td>
      <td>21.43</td>
      <td>21.99</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1997</th>
      <th>0.00</th>
      <td>16.67</td>
      <td>18.02</td>
      <td>16.36</td>
      <td>17.09</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>19.01</td>
      <td>19.47</td>
      <td>18.63</td>
      <td>19.02</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>19.51</td>
      <td>20.04</td>
      <td>19.14</td>
      <td>19.47</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>19.87</td>
      <td>20.51</td>
      <td>19.48</td>
      <td>19.90</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>20.37</td>
      <td>20.96</td>
      <td>19.88</td>
      <td>20.39</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>21.01</td>
      <td>21.54</td>
      <td>20.49</td>
      <td>20.95</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>21.54</td>
      <td>22.24</td>
      <td>21.03</td>
      <td>21.53</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>22.85</td>
      <td>23.40</td>
      <td>22.05</td>
      <td>22.75</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>24.66</td>
      <td>25.17</td>
      <td>24.04</td>
      <td>24.49</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>28.71</td>
      <td>28.92</td>
      <td>27.29</td>
      <td>28.43</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>45.69</td>
      <td>48.64</td>
      <td>36.43</td>
      <td>38.20</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1998</th>
      <th>0.00</th>
      <td>16.42</td>
      <td>16.50</td>
      <td>16.10</td>
      <td>16.23</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>19.07</td>
      <td>19.56</td>
      <td>18.76</td>
      <td>18.99</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>20.09</td>
      <td>20.66</td>
      <td>19.63</td>
      <td>20.18</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>21.01</td>
      <td>21.60</td>
      <td>20.39</td>
      <td>21.00</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>21.99</td>
      <td>22.89</td>
      <td>21.55</td>
      <td>22.06</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>23.30</td>
      <td>24.01</td>
      <td>22.62</td>
      <td>23.14</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>24.91</td>
      <td>25.99</td>
      <td>24.06</td>
      <td>24.94</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>27.48</td>
      <td>28.72</td>
      <td>26.80</td>
      <td>27.89</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>31.12</td>
      <td>32.52</td>
      <td>29.54</td>
      <td>31.12</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>37.78</td>
      <td>39.42</td>
      <td>36.05</td>
      <td>36.62</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>47.95</td>
      <td>49.53</td>
      <td>45.58</td>
      <td>45.74</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">1999</th>
      <th>0.00</th>
      <td>18.05</td>
      <td>18.48</td>
      <td>17.07</td>
      <td>17.42</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>20.98</td>
      <td>21.64</td>
      <td>20.56</td>
      <td>21.09</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>22.07</td>
      <td>22.84</td>
      <td>21.55</td>
      <td>21.91</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>22.60</td>
      <td>23.35</td>
      <td>22.12</td>
      <td>22.71</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>23.39</td>
      <td>24.04</td>
      <td>22.78</td>
      <td>23.30</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>24.12</td>
      <td>24.82</td>
      <td>23.43</td>
      <td>24.10</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>24.79</td>
      <td>25.55</td>
      <td>24.21</td>
      <td>24.79</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>25.57</td>
      <td>26.49</td>
      <td>24.86</td>
      <td>25.58</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>26.66</td>
      <td>27.77</td>
      <td>25.94</td>
      <td>26.62</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>28.57</td>
      <td>29.61</td>
      <td>27.63</td>
      <td>28.35</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>32.62</td>
      <td>33.66</td>
      <td>31.13</td>
      <td>32.98</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2000</th>
      <th>0.00</th>
      <td>16.81</td>
      <td>17.06</td>
      <td>16.28</td>
      <td>16.53</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>19.03</td>
      <td>19.29</td>
      <td>18.77</td>
      <td>18.95</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>20.20</td>
      <td>20.52</td>
      <td>19.71</td>
      <td>20.03</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>21.29</td>
      <td>21.75</td>
      <td>20.71</td>
      <td>21.24</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>22.20</td>
      <td>22.98</td>
      <td>21.62</td>
      <td>22.23</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>23.39</td>
      <td>24.14</td>
      <td>22.73</td>
      <td>23.24</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>24.34</td>
      <td>25.02</td>
      <td>23.59</td>
      <td>24.30</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>25.33</td>
      <td>26.14</td>
      <td>24.61</td>
      <td>25.08</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>26.54</td>
      <td>27.41</td>
      <td>25.85</td>
      <td>26.53</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>27.97</td>
      <td>28.83</td>
      <td>27.05</td>
      <td>27.69</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>33.70</td>
      <td>34.31</td>
      <td>30.56</td>
      <td>33.49</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2001</th>
      <th>0.00</th>
      <td>19.21</td>
      <td>19.37</td>
      <td>18.74</td>
      <td>18.76</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>21.04</td>
      <td>21.55</td>
      <td>20.52</td>
      <td>20.74</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>21.92</td>
      <td>22.36</td>
      <td>21.43</td>
      <td>21.81</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>22.64</td>
      <td>23.13</td>
      <td>22.18</td>
      <td>22.57</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>23.49</td>
      <td>24.13</td>
      <td>23.00</td>
      <td>23.53</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>24.57</td>
      <td>25.22</td>
      <td>24.04</td>
      <td>24.26</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>25.62</td>
      <td>26.18</td>
      <td>25.02</td>
      <td>25.62</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>27.95</td>
      <td>28.72</td>
      <td>27.07</td>
      <td>27.43</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>30.23</td>
      <td>31.05</td>
      <td>29.04</td>
      <td>29.82</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>32.94</td>
      <td>34.11</td>
      <td>32.05</td>
      <td>32.27</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>48.93</td>
      <td>49.35</td>
      <td>42.66</td>
      <td>43.74</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2002</th>
      <th>0.00</th>
      <td>17.23</td>
      <td>17.51</td>
      <td>17.02</td>
      <td>17.40</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>19.31</td>
      <td>19.81</td>
      <td>19.00</td>
      <td>19.30</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>20.73</td>
      <td>21.07</td>
      <td>20.10</td>
      <td>20.39</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>22.05</td>
      <td>22.62</td>
      <td>21.35</td>
      <td>21.92</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>23.93</td>
      <td>24.61</td>
      <td>22.96</td>
      <td>23.75</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>26.35</td>
      <td>27.37</td>
      <td>25.74</td>
      <td>26.39</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>28.57</td>
      <td>29.59</td>
      <td>27.84</td>
      <td>28.53</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>31.17</td>
      <td>31.71</td>
      <td>29.96</td>
      <td>30.81</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>34.80</td>
      <td>35.60</td>
      <td>33.62</td>
      <td>34.10</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>37.52</td>
      <td>38.77</td>
      <td>36.18</td>
      <td>37.33</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>48.17</td>
      <td>48.46</td>
      <td>42.05</td>
      <td>45.08</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2003</th>
      <th>0.00</th>
      <td>15.59</td>
      <td>16.19</td>
      <td>14.66</td>
      <td>15.58</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>17.05</td>
      <td>17.42</td>
      <td>16.51</td>
      <td>16.82</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>18.00</td>
      <td>18.34</td>
      <td>17.59</td>
      <td>17.76</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>18.91</td>
      <td>19.35</td>
      <td>18.38</td>
      <td>18.67</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>19.52</td>
      <td>19.87</td>
      <td>19.10</td>
      <td>19.40</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>20.06</td>
      <td>20.46</td>
      <td>19.61</td>
      <td>19.85</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>20.97</td>
      <td>21.28</td>
      <td>20.44</td>
      <td>20.80</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>22.43</td>
      <td>22.85</td>
      <td>21.79</td>
      <td>22.25</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>28.30</td>
      <td>28.68</td>
      <td>27.52</td>
      <td>27.92</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>31.45</td>
      <td>31.97</td>
      <td>30.83</td>
      <td>31.25</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>35.21</td>
      <td>35.66</td>
      <td>33.99</td>
      <td>34.69</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2004</th>
      <th>0.00</th>
      <td>11.41</td>
      <td>11.64</td>
      <td>11.14</td>
      <td>11.23</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>13.07</td>
      <td>13.39</td>
      <td>12.77</td>
      <td>13.09</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>13.98</td>
      <td>14.41</td>
      <td>13.62</td>
      <td>13.92</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>14.73</td>
      <td>15.11</td>
      <td>14.17</td>
      <td>14.55</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>15.22</td>
      <td>15.57</td>
      <td>14.58</td>
      <td>14.97</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>15.45</td>
      <td>15.97</td>
      <td>14.98</td>
      <td>15.32</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>15.88</td>
      <td>16.48</td>
      <td>15.32</td>
      <td>15.76</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>16.37</td>
      <td>16.81</td>
      <td>15.79</td>
      <td>16.27</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>16.86</td>
      <td>17.53</td>
      <td>16.22</td>
      <td>16.77</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>18.45</td>
      <td>18.86</td>
      <td>17.61</td>
      <td>18.13</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>21.06</td>
      <td>22.67</td>
      <td>20.61</td>
      <td>21.58</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2005</th>
      <th>0.00</th>
      <td>10.23</td>
      <td>10.48</td>
      <td>9.88</td>
      <td>10.23</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.09</td>
      <td>11.38</td>
      <td>10.81</td>
      <td>11.10</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>11.58</td>
      <td>11.92</td>
      <td>11.22</td>
      <td>11.52</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>11.97</td>
      <td>12.30</td>
      <td>11.52</td>
      <td>11.91</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>12.23</td>
      <td>12.61</td>
      <td>11.91</td>
      <td>12.25</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>12.68</td>
      <td>12.99</td>
      <td>12.23</td>
      <td>12.52</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>13.12</td>
      <td>13.47</td>
      <td>12.57</td>
      <td>13.09</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>13.57</td>
      <td>13.92</td>
      <td>13.04</td>
      <td>13.42</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>14.03</td>
      <td>14.44</td>
      <td>13.46</td>
      <td>14.04</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>14.85</td>
      <td>15.66</td>
      <td>14.27</td>
      <td>14.84</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>18.33</td>
      <td>18.59</td>
      <td>16.41</td>
      <td>17.74</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2006</th>
      <th>0.00</th>
      <td>9.68</td>
      <td>10.06</td>
      <td>9.39</td>
      <td>9.90</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.01</td>
      <td>11.26</td>
      <td>10.59</td>
      <td>10.79</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>11.30</td>
      <td>11.57</td>
      <td>10.92</td>
      <td>11.19</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>11.51</td>
      <td>11.89</td>
      <td>11.19</td>
      <td>11.52</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>11.92</td>
      <td>12.17</td>
      <td>11.51</td>
      <td>11.75</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>12.22</td>
      <td>12.47</td>
      <td>11.78</td>
      <td>12.00</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>12.52</td>
      <td>12.91</td>
      <td>12.11</td>
      <td>12.39</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>13.09</td>
      <td>13.61</td>
      <td>12.71</td>
      <td>13.04</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>14.44</td>
      <td>14.93</td>
      <td>13.86</td>
      <td>14.33</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>16.16</td>
      <td>17.08</td>
      <td>15.27</td>
      <td>16.21</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>23.45</td>
      <td>23.81</td>
      <td>21.45</td>
      <td>23.81</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2007</th>
      <th>0.00</th>
      <td>9.99</td>
      <td>10.26</td>
      <td>9.70</td>
      <td>9.89</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.09</td>
      <td>11.48</td>
      <td>10.52</td>
      <td>11.10</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>12.77</td>
      <td>13.27</td>
      <td>12.48</td>
      <td>12.83</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>13.48</td>
      <td>13.97</td>
      <td>12.92</td>
      <td>13.42</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>14.91</td>
      <td>15.51</td>
      <td>14.24</td>
      <td>14.72</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>16.39</td>
      <td>17.28</td>
      <td>15.31</td>
      <td>16.43</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>18.65</td>
      <td>19.42</td>
      <td>17.49</td>
      <td>18.53</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>20.47</td>
      <td>22.09</td>
      <td>19.68</td>
      <td>20.74</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>23.35</td>
      <td>24.17</td>
      <td>22.00</td>
      <td>22.96</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>25.79</td>
      <td>26.72</td>
      <td>23.83</td>
      <td>25.25</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>32.68</td>
      <td>37.50</td>
      <td>30.44</td>
      <td>31.09</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2008</th>
      <th>0.00</th>
      <td>16.30</td>
      <td>17.84</td>
      <td>15.82</td>
      <td>16.30</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>19.81</td>
      <td>20.55</td>
      <td>19.05</td>
      <td>19.66</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>21.18</td>
      <td>21.85</td>
      <td>20.36</td>
      <td>21.04</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>22.65</td>
      <td>23.47</td>
      <td>21.80</td>
      <td>22.64</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>23.76</td>
      <td>24.42</td>
      <td>22.70</td>
      <td>23.52</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>25.38</td>
      <td>25.96</td>
      <td>23.90</td>
      <td>25.10</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>26.62</td>
      <td>28.37</td>
      <td>25.46</td>
      <td>26.73</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>32.30</td>
      <td>33.91</td>
      <td>28.97</td>
      <td>31.38</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>49.00</td>
      <td>53.08</td>
      <td>44.87</td>
      <td>49.00</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>62.52</td>
      <td>65.78</td>
      <td>58.33</td>
      <td>60.86</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>80.74</td>
      <td>89.53</td>
      <td>72.76</td>
      <td>80.86</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2009</th>
      <th>0.00</th>
      <td>19.54</td>
      <td>19.67</td>
      <td>19.25</td>
      <td>19.47</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>21.99</td>
      <td>22.76</td>
      <td>21.50</td>
      <td>22.11</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>23.88</td>
      <td>24.35</td>
      <td>22.99</td>
      <td>23.57</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>24.91</td>
      <td>25.72</td>
      <td>24.26</td>
      <td>24.78</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>25.92</td>
      <td>26.64</td>
      <td>24.95</td>
      <td>25.64</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>28.95</td>
      <td>29.56</td>
      <td>27.27</td>
      <td>28.57</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>31.12</td>
      <td>32.64</td>
      <td>30.04</td>
      <td>31.11</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>37.20</td>
      <td>38.03</td>
      <td>36.07</td>
      <td>36.73</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>42.21</td>
      <td>43.67</td>
      <td>40.75</td>
      <td>42.25</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>45.71</td>
      <td>47.33</td>
      <td>43.82</td>
      <td>45.43</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>52.65</td>
      <td>57.36</td>
      <td>49.27</td>
      <td>56.65</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2010</th>
      <th>0.00</th>
      <td>15.44</td>
      <td>16.00</td>
      <td>15.23</td>
      <td>15.45</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>17.22</td>
      <td>17.85</td>
      <td>16.79</td>
      <td>17.29</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>18.04</td>
      <td>18.55</td>
      <td>17.56</td>
      <td>17.91</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>19.26</td>
      <td>19.70</td>
      <td>18.44</td>
      <td>18.86</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>20.47</td>
      <td>21.42</td>
      <td>19.60</td>
      <td>20.21</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>21.94</td>
      <td>22.60</td>
      <td>21.24</td>
      <td>21.72</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>22.88</td>
      <td>23.75</td>
      <td>22.17</td>
      <td>22.69</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>24.45</td>
      <td>25.61</td>
      <td>23.31</td>
      <td>24.40</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>26.32</td>
      <td>27.24</td>
      <td>24.98</td>
      <td>25.99</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>29.52</td>
      <td>31.14</td>
      <td>28.06</td>
      <td>29.63</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>47.66</td>
      <td>48.20</td>
      <td>40.30</td>
      <td>45.79</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2011</th>
      <th>0.00</th>
      <td>14.31</td>
      <td>14.99</td>
      <td>14.27</td>
      <td>14.62</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>16.29</td>
      <td>16.74</td>
      <td>15.84</td>
      <td>16.06</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>17.00</td>
      <td>17.73</td>
      <td>16.34</td>
      <td>17.07</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>17.91</td>
      <td>18.57</td>
      <td>17.14</td>
      <td>17.75</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>18.95</td>
      <td>19.70</td>
      <td>17.94</td>
      <td>18.94</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>20.66</td>
      <td>21.62</td>
      <td>19.80</td>
      <td>20.72</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>24.06</td>
      <td>25.15</td>
      <td>22.96</td>
      <td>24.31</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>29.62</td>
      <td>31.57</td>
      <td>28.72</td>
      <td>29.93</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>32.96</td>
      <td>34.19</td>
      <td>31.47</td>
      <td>32.64</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>36.53</td>
      <td>38.50</td>
      <td>34.27</td>
      <td>36.20</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>46.18</td>
      <td>48.00</td>
      <td>41.51</td>
      <td>48.00</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2012</th>
      <th>0.00</th>
      <td>13.68</td>
      <td>14.08</td>
      <td>13.30</td>
      <td>13.45</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>14.96</td>
      <td>15.50</td>
      <td>14.49</td>
      <td>15.04</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>15.60</td>
      <td>16.19</td>
      <td>15.13</td>
      <td>15.56</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>16.12</td>
      <td>16.68</td>
      <td>15.70</td>
      <td>16.26</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>16.96</td>
      <td>17.44</td>
      <td>16.30</td>
      <td>16.72</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>17.65</td>
      <td>18.12</td>
      <td>16.96</td>
      <td>17.52</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>18.18</td>
      <td>18.81</td>
      <td>17.60</td>
      <td>18.07</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>18.89</td>
      <td>19.62</td>
      <td>17.98</td>
      <td>18.63</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>19.91</td>
      <td>20.70</td>
      <td>18.96</td>
      <td>19.55</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>21.67</td>
      <td>22.69</td>
      <td>20.76</td>
      <td>21.49</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>26.35</td>
      <td>27.73</td>
      <td>25.72</td>
      <td>26.66</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2013</th>
      <th>0.00</th>
      <td>11.52</td>
      <td>11.75</td>
      <td>11.05</td>
      <td>11.30</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>12.66</td>
      <td>12.99</td>
      <td>12.32</td>
      <td>12.53</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>12.93</td>
      <td>13.33</td>
      <td>12.62</td>
      <td>12.82</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>13.24</td>
      <td>13.63</td>
      <td>12.85</td>
      <td>13.15</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>13.47</td>
      <td>13.89</td>
      <td>13.10</td>
      <td>13.48</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>13.72</td>
      <td>14.22</td>
      <td>13.38</td>
      <td>13.74</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>14.12</td>
      <td>14.62</td>
      <td>13.74</td>
      <td>14.07</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>14.73</td>
      <td>15.23</td>
      <td>14.14</td>
      <td>14.64</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>15.89</td>
      <td>16.44</td>
      <td>14.98</td>
      <td>15.61</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>16.79</td>
      <td>17.48</td>
      <td>16.15</td>
      <td>16.64</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>20.87</td>
      <td>21.91</td>
      <td>19.04</td>
      <td>20.49</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2014</th>
      <th>0.00</th>
      <td>10.40</td>
      <td>10.76</td>
      <td>10.28</td>
      <td>10.32</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.69</td>
      <td>12.06</td>
      <td>11.41</td>
      <td>11.65</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>12.24</td>
      <td>12.62</td>
      <td>11.88</td>
      <td>12.13</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>12.66</td>
      <td>13.23</td>
      <td>12.24</td>
      <td>12.64</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>13.16</td>
      <td>13.78</td>
      <td>12.83</td>
      <td>13.13</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>13.80</td>
      <td>14.29</td>
      <td>13.28</td>
      <td>13.67</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>14.22</td>
      <td>14.83</td>
      <td>13.79</td>
      <td>14.14</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>14.75</td>
      <td>15.58</td>
      <td>14.14</td>
      <td>14.71</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>15.68</td>
      <td>16.69</td>
      <td>15.08</td>
      <td>15.64</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>16.94</td>
      <td>18.06</td>
      <td>16.00</td>
      <td>17.23</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>29.26</td>
      <td>31.06</td>
      <td>24.64</td>
      <td>25.27</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2015</th>
      <th>0.00</th>
      <td>11.77</td>
      <td>12.22</td>
      <td>10.88</td>
      <td>11.95</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>12.98</td>
      <td>13.40</td>
      <td>12.49</td>
      <td>12.75</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>13.50</td>
      <td>14.08</td>
      <td>12.89</td>
      <td>13.39</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>14.13</td>
      <td>14.75</td>
      <td>13.41</td>
      <td>13.97</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>14.93</td>
      <td>15.63</td>
      <td>14.15</td>
      <td>14.67</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>15.55</td>
      <td>16.29</td>
      <td>14.86</td>
      <td>15.32</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>16.42</td>
      <td>17.19</td>
      <td>15.56</td>
      <td>16.09</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>17.56</td>
      <td>18.67</td>
      <td>16.60</td>
      <td>17.32</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>19.18</td>
      <td>20.41</td>
      <td>18.11</td>
      <td>19.39</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>22.78</td>
      <td>24.26</td>
      <td>21.08</td>
      <td>22.44</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>31.91</td>
      <td>53.29</td>
      <td>29.91</td>
      <td>40.74</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2016</th>
      <th>0.00</th>
      <td>11.32</td>
      <td>11.49</td>
      <td>10.93</td>
      <td>11.27</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>12.23</td>
      <td>12.78</td>
      <td>11.79</td>
      <td>12.15</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>12.86</td>
      <td>13.50</td>
      <td>12.30</td>
      <td>12.83</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>13.39</td>
      <td>14.06</td>
      <td>12.87</td>
      <td>13.34</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>13.86</td>
      <td>14.59</td>
      <td>13.29</td>
      <td>13.72</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>14.57</td>
      <td>15.39</td>
      <td>13.75</td>
      <td>14.31</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>15.51</td>
      <td>16.30</td>
      <td>14.69</td>
      <td>15.23</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>16.49</td>
      <td>17.48</td>
      <td>15.66</td>
      <td>16.32</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>19.52</td>
      <td>20.31</td>
      <td>18.23</td>
      <td>18.75</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>22.27</td>
      <td>23.79</td>
      <td>21.22</td>
      <td>22.29</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>29.01</td>
      <td>32.09</td>
      <td>26.67</td>
      <td>28.14</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2017</th>
      <th>0.00</th>
      <td>9.23</td>
      <td>9.52</td>
      <td>8.56</td>
      <td>9.14</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>9.75</td>
      <td>10.14</td>
      <td>9.43</td>
      <td>9.73</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>9.98</td>
      <td>10.41</td>
      <td>9.68</td>
      <td>9.97</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>10.22</td>
      <td>10.74</td>
      <td>9.87</td>
      <td>10.20</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>10.54</td>
      <td>11.04</td>
      <td>10.12</td>
      <td>10.49</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>10.89</td>
      <td>11.40</td>
      <td>10.34</td>
      <td>10.85</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>11.36</td>
      <td>11.84</td>
      <td>10.80</td>
      <td>11.23</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>11.61</td>
      <td>12.18</td>
      <td>11.12</td>
      <td>11.49</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>11.96</td>
      <td>12.61</td>
      <td>11.45</td>
      <td>11.81</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>12.60</td>
      <td>14.05</td>
      <td>11.79</td>
      <td>12.54</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>16.19</td>
      <td>17.28</td>
      <td>14.97</td>
      <td>16.04</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2018</th>
      <th>0.00</th>
      <td>9.01</td>
      <td>9.31</td>
      <td>8.92</td>
      <td>9.15</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>11.91</td>
      <td>12.41</td>
      <td>11.31</td>
      <td>11.80</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>12.46</td>
      <td>13.07</td>
      <td>11.93</td>
      <td>12.37</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>13.03</td>
      <td>13.74</td>
      <td>12.42</td>
      <td>12.89</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>13.93</td>
      <td>14.63</td>
      <td>13.09</td>
      <td>13.63</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>15.37</td>
      <td>16.72</td>
      <td>14.57</td>
      <td>15.49</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>16.63</td>
      <td>18.19</td>
      <td>15.79</td>
      <td>16.85</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>18.52</td>
      <td>20.60</td>
      <td>17.68</td>
      <td>18.90</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>20.76</td>
      <td>22.31</td>
      <td>19.57</td>
      <td>20.60</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>23.03</td>
      <td>25.88</td>
      <td>20.94</td>
      <td>23.34</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>37.32</td>
      <td>50.30</td>
      <td>29.66</td>
      <td>37.32</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2019</th>
      <th>0.00</th>
      <td>11.55</td>
      <td>11.79</td>
      <td>11.03</td>
      <td>11.54</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>12.65</td>
      <td>13.10</td>
      <td>12.24</td>
      <td>12.61</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>13.11</td>
      <td>13.69</td>
      <td>12.56</td>
      <td>13.02</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>13.73</td>
      <td>14.30</td>
      <td>13.14</td>
      <td>13.56</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>14.22</td>
      <td>14.98</td>
      <td>13.60</td>
      <td>14.23</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>14.92</td>
      <td>15.86</td>
      <td>14.39</td>
      <td>14.87</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>15.66</td>
      <td>16.50</td>
      <td>15.02</td>
      <td>15.67</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>16.32</td>
      <td>17.63</td>
      <td>15.56</td>
      <td>16.23</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>17.86</td>
      <td>19.13</td>
      <td>16.94</td>
      <td>17.56</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>19.45</td>
      <td>21.07</td>
      <td>18.28</td>
      <td>19.13</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>27.54</td>
      <td>28.53</td>
      <td>24.05</td>
      <td>25.45</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2020</th>
      <th>0.00</th>
      <td>12.20</td>
      <td>12.42</td>
      <td>11.75</td>
      <td>12.10</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>15.72</td>
      <td>16.44</td>
      <td>14.95</td>
      <td>15.47</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>22.11</td>
      <td>22.90</td>
      <td>21.16</td>
      <td>21.97</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>23.44</td>
      <td>24.50</td>
      <td>22.25</td>
      <td>23.21</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>25.30</td>
      <td>26.57</td>
      <td>24.14</td>
      <td>25.14</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>27.10</td>
      <td>28.44</td>
      <td>25.53</td>
      <td>26.70</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>28.61</td>
      <td>30.17</td>
      <td>27.14</td>
      <td>28.02</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>30.97</td>
      <td>33.10</td>
      <td>28.37</td>
      <td>31.29</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>34.96</td>
      <td>37.95</td>
      <td>31.91</td>
      <td>34.60</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>44.15</td>
      <td>45.73</td>
      <td>41.10</td>
      <td>41.97</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>82.69</td>
      <td>85.47</td>
      <td>70.37</td>
      <td>82.69</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2021</th>
      <th>0.00</th>
      <td>15.02</td>
      <td>15.54</td>
      <td>14.10</td>
      <td>15.01</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>16.27</td>
      <td>16.98</td>
      <td>15.68</td>
      <td>16.18</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>16.96</td>
      <td>17.65</td>
      <td>16.14</td>
      <td>16.67</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>17.43</td>
      <td>18.18</td>
      <td>16.71</td>
      <td>17.28</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>18.00</td>
      <td>19.05</td>
      <td>17.21</td>
      <td>17.91</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>18.74</td>
      <td>19.92</td>
      <td>17.74</td>
      <td>18.69</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>19.85</td>
      <td>21.34</td>
      <td>18.73</td>
      <td>19.58</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>21.54</td>
      <td>22.66</td>
      <td>19.86</td>
      <td>21.01</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>22.56</td>
      <td>23.89</td>
      <td>21.36</td>
      <td>21.97</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>24.22</td>
      <td>26.56</td>
      <td>22.55</td>
      <td>24.07</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>35.16</td>
      <td>37.51</td>
      <td>29.24</td>
      <td>37.21</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2022</th>
      <th>0.00</th>
      <td>16.57</td>
      <td>17.81</td>
      <td>16.34</td>
      <td>16.60</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>20.61</td>
      <td>21.32</td>
      <td>19.78</td>
      <td>20.31</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>22.06</td>
      <td>22.86</td>
      <td>21.21</td>
      <td>21.67</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>23.17</td>
      <td>24.03</td>
      <td>22.06</td>
      <td>22.79</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>24.27</td>
      <td>25.33</td>
      <td>23.02</td>
      <td>23.93</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>25.54</td>
      <td>26.62</td>
      <td>24.38</td>
      <td>25.47</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>26.88</td>
      <td>28.07</td>
      <td>25.61</td>
      <td>26.30</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>28.42</td>
      <td>29.82</td>
      <td>26.93</td>
      <td>28.11</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>30.27</td>
      <td>32.01</td>
      <td>28.56</td>
      <td>29.92</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>31.90</td>
      <td>33.87</td>
      <td>30.06</td>
      <td>31.62</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>37.50</td>
      <td>38.94</td>
      <td>33.11</td>
      <td>36.45</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2023</th>
      <th>0.00</th>
      <td>11.96</td>
      <td>12.46</td>
      <td>11.81</td>
      <td>12.07</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>13.28</td>
      <td>13.75</td>
      <td>12.87</td>
      <td>13.08</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>14.01</td>
      <td>14.30</td>
      <td>13.50</td>
      <td>13.73</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>14.49</td>
      <td>14.94</td>
      <td>13.94</td>
      <td>14.30</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>15.77</td>
      <td>16.60</td>
      <td>14.93</td>
      <td>15.66</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>16.96</td>
      <td>17.79</td>
      <td>16.35</td>
      <td>16.94</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>17.87</td>
      <td>18.79</td>
      <td>17.07</td>
      <td>17.70</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>19.06</td>
      <td>19.81</td>
      <td>18.18</td>
      <td>18.71</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>19.74</td>
      <td>20.60</td>
      <td>18.89</td>
      <td>19.59</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>21.56</td>
      <td>21.98</td>
      <td>20.23</td>
      <td>20.96</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>27.77</td>
      <td>30.81</td>
      <td>24.00</td>
      <td>26.52</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2024</th>
      <th>0.00</th>
      <td>11.53</td>
      <td>12.23</td>
      <td>10.62</td>
      <td>11.86</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>12.79</td>
      <td>13.13</td>
      <td>12.36</td>
      <td>12.63</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>13.20</td>
      <td>13.56</td>
      <td>12.84</td>
      <td>13.06</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>13.68</td>
      <td>14.10</td>
      <td>13.26</td>
      <td>13.45</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>14.17</td>
      <td>14.62</td>
      <td>13.61</td>
      <td>14.03</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>14.90</td>
      <td>15.41</td>
      <td>14.13</td>
      <td>14.63</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>15.47</td>
      <td>16.47</td>
      <td>14.86</td>
      <td>15.38</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>16.33</td>
      <td>17.47</td>
      <td>15.56</td>
      <td>16.31</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>17.61</td>
      <td>19.30</td>
      <td>16.68</td>
      <td>18.02</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>20.44</td>
      <td>21.14</td>
      <td>18.91</td>
      <td>19.89</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>33.71</td>
      <td>65.73</td>
      <td>24.02</td>
      <td>38.57</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2025</th>
      <th>0.00</th>
      <td>14.09</td>
      <td>14.16</td>
      <td>13.38</td>
      <td>13.47</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>15.15</td>
      <td>15.80</td>
      <td>14.74</td>
      <td>15.04</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>15.88</td>
      <td>16.50</td>
      <td>15.28</td>
      <td>15.72</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>16.40</td>
      <td>17.09</td>
      <td>15.77</td>
      <td>16.31</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>16.79</td>
      <td>17.48</td>
      <td>16.19</td>
      <td>16.64</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>17.45</td>
      <td>18.21</td>
      <td>16.61</td>
      <td>17.20</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>18.25</td>
      <td>19.31</td>
      <td>17.42</td>
      <td>17.96</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>19.52</td>
      <td>21.01</td>
      <td>18.23</td>
      <td>19.13</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>21.16</td>
      <td>22.84</td>
      <td>19.57</td>
      <td>21.21</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>24.57</td>
      <td>26.37</td>
      <td>23.29</td>
      <td>24.66</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>60.13</td>
      <td>60.13</td>
      <td>38.58</td>
      <td>52.33</td>
    </tr>
    <tr>
      <th rowspan="11" valign="top">2026</th>
      <th>0.00</th>
      <td>14.15</td>
      <td>14.58</td>
      <td>13.80</td>
      <td>14.21</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>15.35</td>
      <td>15.67</td>
      <td>14.93</td>
      <td>15.14</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>15.86</td>
      <td>16.36</td>
      <td>15.30</td>
      <td>15.71</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>16.25</td>
      <td>16.93</td>
      <td>15.72</td>
      <td>16.30</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>17.09</td>
      <td>17.83</td>
      <td>16.25</td>
      <td>16.88</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>17.63</td>
      <td>18.91</td>
      <td>16.85</td>
      <td>17.48</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>18.39</td>
      <td>19.51</td>
      <td>17.49</td>
      <td>18.38</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>19.25</td>
      <td>20.79</td>
      <td>18.03</td>
      <td>19.11</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>21.01</td>
      <td>22.33</td>
      <td>19.24</td>
      <td>20.69</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>24.80</td>
      <td>27.44</td>
      <td>23.11</td>
      <td>24.78</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>35.12</td>
      <td>40.03</td>
      <td>29.33</td>
      <td>35.89</td>
    </tr>
  </tbody>
</table>
</div>


And then comparing last year to the current year:


```python
current_year = datetime.now().year
last_year = current_year - 1

print(f"Last year: {last_year}")
vix_deciles_last_year = vix_deciles_by_year.loc[last_year]
display(vix_deciles_last_year)

print(f"Current year: {current_year}")
vix_deciles_current_year = vix_deciles_by_year.loc[current_year]
display(vix_deciles_current_year)
```

    Last year: 2025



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
      <th>Open</th>
      <th>High</th>
      <th>Low</th>
      <th>Close</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0.00</th>
      <td>14.09</td>
      <td>14.16</td>
      <td>13.38</td>
      <td>13.47</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>15.15</td>
      <td>15.80</td>
      <td>14.74</td>
      <td>15.04</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>15.88</td>
      <td>16.50</td>
      <td>15.28</td>
      <td>15.72</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>16.40</td>
      <td>17.09</td>
      <td>15.77</td>
      <td>16.31</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>16.79</td>
      <td>17.48</td>
      <td>16.19</td>
      <td>16.64</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>17.45</td>
      <td>18.21</td>
      <td>16.61</td>
      <td>17.20</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>18.25</td>
      <td>19.31</td>
      <td>17.42</td>
      <td>17.96</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>19.52</td>
      <td>21.01</td>
      <td>18.23</td>
      <td>19.13</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>21.16</td>
      <td>22.84</td>
      <td>19.57</td>
      <td>21.21</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>24.57</td>
      <td>26.37</td>
      <td>23.29</td>
      <td>24.66</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>60.13</td>
      <td>60.13</td>
      <td>38.58</td>
      <td>52.33</td>
    </tr>
  </tbody>
</table>
</div>


    Current year: 2026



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
      <th>Open</th>
      <th>High</th>
      <th>Low</th>
      <th>Close</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0.00</th>
      <td>14.15</td>
      <td>14.58</td>
      <td>13.80</td>
      <td>14.21</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>15.35</td>
      <td>15.67</td>
      <td>14.93</td>
      <td>15.14</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>15.86</td>
      <td>16.36</td>
      <td>15.30</td>
      <td>15.71</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>16.25</td>
      <td>16.93</td>
      <td>15.72</td>
      <td>16.30</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>17.09</td>
      <td>17.83</td>
      <td>16.25</td>
      <td>16.88</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>17.63</td>
      <td>18.91</td>
      <td>16.85</td>
      <td>17.48</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>18.39</td>
      <td>19.51</td>
      <td>17.49</td>
      <td>18.38</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>19.25</td>
      <td>20.79</td>
      <td>18.03</td>
      <td>19.11</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>21.01</td>
      <td>22.33</td>
      <td>19.24</td>
      <td>20.69</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>24.80</td>
      <td>27.44</td>
      <td>23.11</td>
      <td>24.78</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>35.12</td>
      <td>40.03</td>
      <td>29.33</td>
      <td>35.89</td>
    </tr>
  </tbody>
</table>
</div>


## Plots - VIX

### Histogram Distribution - VIX

A quick histogram gives us the distribution for the entire dataset, along with the levels for the mean minus 1 standard deviation, mean, mean plus 1 standard deviation, mean plus 2 standard deviations, mean plus 3 standard deviations, and mean plus 4 standard deviations:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_39_0.png)
    


### Historical Data - VIX

Here's two plots for the dataset. The first covers 1990 - 2009, and the second 2010 - Present. This is the daily high level:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_42_0.png)
    



```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_43_0.png)
    


From these plots, we can see the following:

* The VIX has really only jumped above 50 several times (GFC, COVID, recently in August of 2024)
* The highest levels (> 80) occured only during the GFC & COVID
* Interestingly, the VIX did not ever get above 50 during the .com bubble

### Stats By Year - VIX

Here's the plot for the mean OHLC values for the VIX by year:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_47_0.png)
    


### Stats By Month - VIX

Here's the plot for the mean OHLC values for the VIX by month:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_50_0.png)
    


## Data Overview (VVIX)

Before moving on to generating a signal, let's run the above data overview code again, but this time for the CBOE VVIX. From the [CBOE VVIX website](https://www.cboe.com/us/indices/dashboard/vvix/):

"Volatility is often called a new asset class, and every asset class deserves its own volatility index.  The Cboe VVIX IndexSM represents the expected volatility of the VIX®.  VVIX derives the expected 30-day volatility of VIX by applying the VIX algorithm to VIX options."

Looking at the statistics of the VVIX should give us an idea of the volatility of the VIX.

### Acquire CBOE VVIX Data

First, let's get the data:


```python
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
```

    The first and last date of data for ^VVIX is: 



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
      <th>2007-01-03</th>
      <td>87.63</td>
      <td>87.63</td>
      <td>87.63</td>
      <td>87.63</td>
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
      <th>2026-12-03</th>
      <td>88.18</td>
      <td>91.73</td>
      <td>87.49</td>
      <td>90.77</td>
      <td>0</td>
    </tr>
  </tbody>
</table>
</div>


    Yahoo Finance data complete for ^VVIX
    --------------------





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
      <th>2007-01-03</th>
      <td>87.63</td>
      <td>87.63</td>
      <td>87.63</td>
      <td>87.63</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2007-01-04</th>
      <td>88.19</td>
      <td>88.19</td>
      <td>88.19</td>
      <td>88.19</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2007-01-05</th>
      <td>90.17</td>
      <td>90.17</td>
      <td>90.17</td>
      <td>90.17</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2007-01-08</th>
      <td>92.04</td>
      <td>92.04</td>
      <td>92.04</td>
      <td>92.04</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2007-01-09</th>
      <td>92.76</td>
      <td>92.76</td>
      <td>92.76</td>
      <td>92.76</td>
      <td>0</td>
    </tr>
    <tr>
      <th>...</th>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
    </tr>
    <tr>
      <th>2026-11-27</th>
      <td>107.84</td>
      <td>115.08</td>
      <td>106.82</td>
      <td>111.49</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-11-30</th>
      <td>100.91</td>
      <td>107.63</td>
      <td>100.43</td>
      <td>106.72</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-12-01</th>
      <td>89.93</td>
      <td>95.81</td>
      <td>89.46</td>
      <td>95.35</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>86.95</td>
      <td>93.60</td>
      <td>86.62</td>
      <td>92.47</td>
      <td>0</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>88.18</td>
      <td>91.73</td>
      <td>87.49</td>
      <td>90.77</td>
      <td>0</td>
    </tr>
  </tbody>
</table>
<p>5003 rows × 5 columns</p>
</div>



### Load Data - VVIX

Now that we have the data, let's load it up and take a look:


```python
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
```

### DataFrame Info - VVIX

Now, running `df_info` gives us the following:


```python
df_info(vvix)
```

    The columns, shape, and data types are:
    <class 'pandas.DataFrame'>
    DatetimeIndex: 5003 entries, 2007-01-03 to 2026-12-03
    Data columns (total 4 columns):
     #   Column  Non-Null Count  Dtype  
    ---  ------  --------------  -----  
     0   Close   5003 non-null   float64
     1   High    5003 non-null   float64
     2   Low     5003 non-null   float64
     3   Open    5003 non-null   float64
    dtypes: float64(4)
    memory usage: 195.4 KB
    None
    The first 5 rows are:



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
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2007-01-03</th>
      <td>87.63</td>
      <td>87.63</td>
      <td>87.63</td>
      <td>87.63</td>
    </tr>
    <tr>
      <th>2007-01-04</th>
      <td>88.19</td>
      <td>88.19</td>
      <td>88.19</td>
      <td>88.19</td>
    </tr>
    <tr>
      <th>2007-01-05</th>
      <td>90.17</td>
      <td>90.17</td>
      <td>90.17</td>
      <td>90.17</td>
    </tr>
    <tr>
      <th>2007-01-08</th>
      <td>92.04</td>
      <td>92.04</td>
      <td>92.04</td>
      <td>92.04</td>
    </tr>
    <tr>
      <th>2007-01-09</th>
      <td>92.76</td>
      <td>92.76</td>
      <td>92.76</td>
      <td>92.76</td>
    </tr>
  </tbody>
</table>
</div>


    The last 5 rows are:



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
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2026-11-27</th>
      <td>107.84</td>
      <td>115.08</td>
      <td>106.82</td>
      <td>111.49</td>
    </tr>
    <tr>
      <th>2026-11-30</th>
      <td>100.91</td>
      <td>107.63</td>
      <td>100.43</td>
      <td>106.72</td>
    </tr>
    <tr>
      <th>2026-12-01</th>
      <td>89.93</td>
      <td>95.81</td>
      <td>89.46</td>
      <td>95.35</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>86.95</td>
      <td>93.60</td>
      <td>86.62</td>
      <td>92.47</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>88.18</td>
      <td>91.73</td>
      <td>87.49</td>
      <td>90.77</td>
    </tr>
  </tbody>
</table>
</div>


### Statistics - VVIX

Here are the statistics for the VVIX, generated in the same manner as above for the VIX:


```python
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
      <th>Close</th>
      <th>High</th>
      <th>Low</th>
      <th>Open</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>count</th>
      <td>5003.00</td>
      <td>5003.00</td>
      <td>5003.00</td>
      <td>5003.00</td>
    </tr>
    <tr>
      <th>mean</th>
      <td>93.92</td>
      <td>96.10</td>
      <td>92.28</td>
      <td>94.19</td>
    </tr>
    <tr>
      <th>std</th>
      <td>16.16</td>
      <td>17.79</td>
      <td>14.78</td>
      <td>16.21</td>
    </tr>
    <tr>
      <th>min</th>
      <td>59.74</td>
      <td>59.74</td>
      <td>59.31</td>
      <td>59.31</td>
    </tr>
    <tr>
      <th>25%</th>
      <td>83.02</td>
      <td>84.15</td>
      <td>82.02</td>
      <td>83.20</td>
    </tr>
    <tr>
      <th>50%</th>
      <td>91.25</td>
      <td>93.10</td>
      <td>90.02</td>
      <td>91.60</td>
    </tr>
    <tr>
      <th>75%</th>
      <td>102.37</td>
      <td>105.45</td>
      <td>100.06</td>
      <td>102.77</td>
    </tr>
    <tr>
      <th>max</th>
      <td>207.59</td>
      <td>212.22</td>
      <td>187.27</td>
      <td>212.22</td>
    </tr>
    <tr>
      <th>mean + -1 std</th>
      <td>77.76</td>
      <td>78.31</td>
      <td>77.49</td>
      <td>77.98</td>
    </tr>
    <tr>
      <th>mean + 0 std</th>
      <td>93.92</td>
      <td>96.10</td>
      <td>92.28</td>
      <td>94.19</td>
    </tr>
    <tr>
      <th>mean + 1 std</th>
      <td>110.08</td>
      <td>113.89</td>
      <td>107.06</td>
      <td>110.39</td>
    </tr>
    <tr>
      <th>mean + 2 std</th>
      <td>126.24</td>
      <td>131.68</td>
      <td>121.85</td>
      <td>126.60</td>
    </tr>
    <tr>
      <th>mean + 3 std</th>
      <td>142.40</td>
      <td>149.48</td>
      <td>136.63</td>
      <td>142.81</td>
    </tr>
    <tr>
      <th>mean + 4 std</th>
      <td>158.56</td>
      <td>167.27</td>
      <td>151.41</td>
      <td>159.01</td>
    </tr>
    <tr>
      <th>mean + 5 std</th>
      <td>174.72</td>
      <td>185.06</td>
      <td>166.20</td>
      <td>175.22</td>
    </tr>
  </tbody>
</table>
</div>


We can also run the statistics individually for each year:


```python
# Group by year and calculate mean and std for OHLC
vvix_stats_by_year = vvix.groupby(vvix.index.year)[["Open", "High", "Low", "Close"]].agg(["mean", "std", "min", "max"])

# Flatten the column MultiIndex
vvix_stats_by_year.columns = ['_'.join(col).strip() for col in vvix_stats_by_year.columns.values]
vvix_stats_by_year.index.name = "Year"

display(vvix_stats_by_year)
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
      <th>Open_mean</th>
      <th>Open_std</th>
      <th>Open_min</th>
      <th>Open_max</th>
      <th>High_mean</th>
      <th>High_std</th>
      <th>High_min</th>
      <th>High_max</th>
      <th>Low_mean</th>
      <th>Low_std</th>
      <th>Low_min</th>
      <th>Low_max</th>
      <th>Close_mean</th>
      <th>Close_std</th>
      <th>Close_min</th>
      <th>Close_max</th>
    </tr>
    <tr>
      <th>Year</th>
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
      <th>2007</th>
      <td>87.68</td>
      <td>13.31</td>
      <td>63.52</td>
      <td>142.99</td>
      <td>87.68</td>
      <td>13.31</td>
      <td>63.52</td>
      <td>142.99</td>
      <td>87.68</td>
      <td>13.31</td>
      <td>63.52</td>
      <td>142.99</td>
      <td>87.68</td>
      <td>13.31</td>
      <td>63.52</td>
      <td>142.99</td>
    </tr>
    <tr>
      <th>2008</th>
      <td>81.85</td>
      <td>15.60</td>
      <td>59.74</td>
      <td>134.87</td>
      <td>81.85</td>
      <td>15.60</td>
      <td>59.74</td>
      <td>134.87</td>
      <td>81.85</td>
      <td>15.60</td>
      <td>59.74</td>
      <td>134.87</td>
      <td>81.85</td>
      <td>15.60</td>
      <td>59.74</td>
      <td>134.87</td>
    </tr>
    <tr>
      <th>2009</th>
      <td>79.78</td>
      <td>8.63</td>
      <td>64.95</td>
      <td>104.02</td>
      <td>79.78</td>
      <td>8.63</td>
      <td>64.95</td>
      <td>104.02</td>
      <td>79.78</td>
      <td>8.63</td>
      <td>64.95</td>
      <td>104.02</td>
      <td>79.78</td>
      <td>8.63</td>
      <td>64.95</td>
      <td>104.02</td>
    </tr>
    <tr>
      <th>2010</th>
      <td>88.36</td>
      <td>13.07</td>
      <td>64.87</td>
      <td>145.12</td>
      <td>88.36</td>
      <td>13.07</td>
      <td>64.87</td>
      <td>145.12</td>
      <td>88.36</td>
      <td>13.07</td>
      <td>64.87</td>
      <td>145.12</td>
      <td>88.36</td>
      <td>13.07</td>
      <td>64.87</td>
      <td>145.12</td>
    </tr>
    <tr>
      <th>2011</th>
      <td>92.94</td>
      <td>10.21</td>
      <td>75.94</td>
      <td>134.63</td>
      <td>92.94</td>
      <td>10.21</td>
      <td>75.94</td>
      <td>134.63</td>
      <td>92.94</td>
      <td>10.21</td>
      <td>75.94</td>
      <td>134.63</td>
      <td>92.94</td>
      <td>10.21</td>
      <td>75.94</td>
      <td>134.63</td>
    </tr>
    <tr>
      <th>2012</th>
      <td>94.84</td>
      <td>8.38</td>
      <td>78.42</td>
      <td>117.44</td>
      <td>94.84</td>
      <td>8.38</td>
      <td>78.42</td>
      <td>117.44</td>
      <td>94.84</td>
      <td>8.38</td>
      <td>78.42</td>
      <td>117.44</td>
      <td>94.84</td>
      <td>8.38</td>
      <td>78.42</td>
      <td>117.44</td>
    </tr>
    <tr>
      <th>2013</th>
      <td>80.52</td>
      <td>8.97</td>
      <td>62.71</td>
      <td>111.43</td>
      <td>80.52</td>
      <td>8.97</td>
      <td>62.71</td>
      <td>111.43</td>
      <td>80.52</td>
      <td>8.97</td>
      <td>62.71</td>
      <td>111.43</td>
      <td>80.52</td>
      <td>8.97</td>
      <td>62.71</td>
      <td>111.43</td>
    </tr>
    <tr>
      <th>2014</th>
      <td>83.01</td>
      <td>14.33</td>
      <td>61.76</td>
      <td>138.60</td>
      <td>83.01</td>
      <td>14.33</td>
      <td>61.76</td>
      <td>138.60</td>
      <td>83.01</td>
      <td>14.33</td>
      <td>61.76</td>
      <td>138.60</td>
      <td>83.01</td>
      <td>14.33</td>
      <td>61.76</td>
      <td>138.60</td>
    </tr>
    <tr>
      <th>2015</th>
      <td>95.44</td>
      <td>15.59</td>
      <td>73.07</td>
      <td>212.22</td>
      <td>98.47</td>
      <td>16.39</td>
      <td>76.41</td>
      <td>212.22</td>
      <td>92.15</td>
      <td>13.35</td>
      <td>72.20</td>
      <td>148.68</td>
      <td>94.82</td>
      <td>14.75</td>
      <td>73.18</td>
      <td>168.75</td>
    </tr>
    <tr>
      <th>2016</th>
      <td>93.36</td>
      <td>10.02</td>
      <td>77.96</td>
      <td>131.95</td>
      <td>95.82</td>
      <td>10.86</td>
      <td>78.86</td>
      <td>132.42</td>
      <td>90.54</td>
      <td>8.99</td>
      <td>76.17</td>
      <td>115.15</td>
      <td>92.80</td>
      <td>10.07</td>
      <td>76.17</td>
      <td>125.13</td>
    </tr>
    <tr>
      <th>2017</th>
      <td>90.50</td>
      <td>8.65</td>
      <td>75.09</td>
      <td>134.98</td>
      <td>92.94</td>
      <td>9.64</td>
      <td>77.34</td>
      <td>135.32</td>
      <td>87.85</td>
      <td>7.78</td>
      <td>71.75</td>
      <td>117.29</td>
      <td>90.01</td>
      <td>8.80</td>
      <td>75.64</td>
      <td>135.32</td>
    </tr>
    <tr>
      <th>2018</th>
      <td>102.60</td>
      <td>13.22</td>
      <td>83.70</td>
      <td>176.72</td>
      <td>106.27</td>
      <td>16.26</td>
      <td>85.00</td>
      <td>203.73</td>
      <td>99.17</td>
      <td>11.31</td>
      <td>82.60</td>
      <td>165.35</td>
      <td>102.26</td>
      <td>14.04</td>
      <td>83.21</td>
      <td>180.61</td>
    </tr>
    <tr>
      <th>2019</th>
      <td>91.28</td>
      <td>8.43</td>
      <td>75.58</td>
      <td>112.75</td>
      <td>93.61</td>
      <td>8.98</td>
      <td>75.95</td>
      <td>117.63</td>
      <td>88.90</td>
      <td>7.86</td>
      <td>74.36</td>
      <td>111.48</td>
      <td>91.03</td>
      <td>8.36</td>
      <td>74.98</td>
      <td>114.40</td>
    </tr>
    <tr>
      <th>2020</th>
      <td>118.64</td>
      <td>19.32</td>
      <td>88.39</td>
      <td>203.03</td>
      <td>121.91</td>
      <td>20.88</td>
      <td>88.54</td>
      <td>209.76</td>
      <td>115.05</td>
      <td>17.37</td>
      <td>85.31</td>
      <td>187.27</td>
      <td>118.36</td>
      <td>19.39</td>
      <td>86.87</td>
      <td>207.59</td>
    </tr>
    <tr>
      <th>2021</th>
      <td>115.51</td>
      <td>9.37</td>
      <td>96.09</td>
      <td>151.35</td>
      <td>119.29</td>
      <td>11.70</td>
      <td>98.36</td>
      <td>168.78</td>
      <td>111.99</td>
      <td>8.14</td>
      <td>95.92</td>
      <td>144.19</td>
      <td>115.32</td>
      <td>10.20</td>
      <td>97.09</td>
      <td>157.69</td>
    </tr>
    <tr>
      <th>2022</th>
      <td>102.58</td>
      <td>18.01</td>
      <td>76.48</td>
      <td>161.09</td>
      <td>105.32</td>
      <td>19.16</td>
      <td>77.93</td>
      <td>172.82</td>
      <td>99.17</td>
      <td>16.81</td>
      <td>76.13</td>
      <td>153.26</td>
      <td>101.81</td>
      <td>17.81</td>
      <td>77.05</td>
      <td>154.38</td>
    </tr>
    <tr>
      <th>2023</th>
      <td>90.95</td>
      <td>8.64</td>
      <td>74.43</td>
      <td>127.73</td>
      <td>93.72</td>
      <td>9.98</td>
      <td>75.31</td>
      <td>137.65</td>
      <td>88.01</td>
      <td>7.37</td>
      <td>72.27</td>
      <td>119.64</td>
      <td>90.34</td>
      <td>8.38</td>
      <td>73.88</td>
      <td>124.75</td>
    </tr>
    <tr>
      <th>2024</th>
      <td>92.88</td>
      <td>15.06</td>
      <td>59.31</td>
      <td>169.68</td>
      <td>97.32</td>
      <td>18.33</td>
      <td>74.79</td>
      <td>192.49</td>
      <td>89.51</td>
      <td>13.16</td>
      <td>59.31</td>
      <td>137.05</td>
      <td>92.81</td>
      <td>15.60</td>
      <td>73.26</td>
      <td>173.32</td>
    </tr>
    <tr>
      <th>2025</th>
      <td>101.94</td>
      <td>12.83</td>
      <td>83.19</td>
      <td>186.33</td>
      <td>106.13</td>
      <td>15.40</td>
      <td>84.54</td>
      <td>189.03</td>
      <td>98.38</td>
      <td>10.11</td>
      <td>81.72</td>
      <td>146.51</td>
      <td>101.32</td>
      <td>12.36</td>
      <td>81.89</td>
      <td>170.92</td>
    </tr>
    <tr>
      <th>2026</th>
      <td>100.11</td>
      <td>11.93</td>
      <td>82.42</td>
      <td>137.07</td>
      <td>103.38</td>
      <td>13.30</td>
      <td>84.62</td>
      <td>146.55</td>
      <td>96.74</td>
      <td>10.39</td>
      <td>81.51</td>
      <td>127.68</td>
      <td>99.52</td>
      <td>12.22</td>
      <td>82.59</td>
      <td>140.44</td>
    </tr>
  </tbody>
</table>
</div>


And finally, we can run the statistics individually for each month:


```python
# Group by month and calculate mean and std for OHLC
vvix_stats_by_month = vvix.groupby(vvix.index.month)[["Open", "High", "Low", "Close"]].agg(["mean", "std", "min", "max"])

# Flatten the column MultiIndex
vvix_stats_by_month.columns = ['_'.join(col).strip() for col in vvix_stats_by_month.columns.values]
vvix_stats_by_month.index.name = "Month"

display(vvix_stats_by_month)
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
      <th>Open_mean</th>
      <th>Open_std</th>
      <th>Open_min</th>
      <th>Open_max</th>
      <th>High_mean</th>
      <th>High_std</th>
      <th>High_min</th>
      <th>High_max</th>
      <th>Low_mean</th>
      <th>Low_std</th>
      <th>Low_min</th>
      <th>Low_max</th>
      <th>Close_mean</th>
      <th>Close_std</th>
      <th>Close_min</th>
      <th>Close_max</th>
    </tr>
    <tr>
      <th>Month</th>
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
      <th>1</th>
      <td>92.79</td>
      <td>15.40</td>
      <td>64.87</td>
      <td>161.09</td>
      <td>94.74</td>
      <td>17.36</td>
      <td>64.87</td>
      <td>172.82</td>
      <td>90.96</td>
      <td>13.99</td>
      <td>64.87</td>
      <td>153.26</td>
      <td>92.54</td>
      <td>15.52</td>
      <td>64.87</td>
      <td>157.69</td>
    </tr>
    <tr>
      <th>2</th>
      <td>94.21</td>
      <td>18.11</td>
      <td>65.47</td>
      <td>176.72</td>
      <td>96.22</td>
      <td>20.53</td>
      <td>65.47</td>
      <td>203.73</td>
      <td>92.02</td>
      <td>16.28</td>
      <td>65.47</td>
      <td>165.35</td>
      <td>93.82</td>
      <td>18.41</td>
      <td>65.47</td>
      <td>180.61</td>
    </tr>
    <tr>
      <th>3</th>
      <td>96.72</td>
      <td>22.04</td>
      <td>66.97</td>
      <td>203.03</td>
      <td>98.91</td>
      <td>23.94</td>
      <td>66.97</td>
      <td>209.76</td>
      <td>94.18</td>
      <td>19.80</td>
      <td>66.97</td>
      <td>187.27</td>
      <td>96.27</td>
      <td>21.94</td>
      <td>66.97</td>
      <td>207.59</td>
    </tr>
    <tr>
      <th>4</th>
      <td>92.75</td>
      <td>18.81</td>
      <td>59.74</td>
      <td>186.33</td>
      <td>94.60</td>
      <td>20.30</td>
      <td>59.74</td>
      <td>189.03</td>
      <td>90.80</td>
      <td>17.00</td>
      <td>59.74</td>
      <td>152.01</td>
      <td>92.39</td>
      <td>18.34</td>
      <td>59.74</td>
      <td>170.92</td>
    </tr>
    <tr>
      <th>5</th>
      <td>92.35</td>
      <td>16.55</td>
      <td>61.76</td>
      <td>145.18</td>
      <td>94.03</td>
      <td>17.58</td>
      <td>61.76</td>
      <td>151.50</td>
      <td>90.62</td>
      <td>15.78</td>
      <td>61.76</td>
      <td>145.12</td>
      <td>91.87</td>
      <td>16.41</td>
      <td>61.76</td>
      <td>146.28</td>
    </tr>
    <tr>
      <th>6</th>
      <td>93.18</td>
      <td>14.53</td>
      <td>63.52</td>
      <td>155.48</td>
      <td>94.85</td>
      <td>15.77</td>
      <td>63.52</td>
      <td>172.21</td>
      <td>91.44</td>
      <td>13.48</td>
      <td>63.52</td>
      <td>140.15</td>
      <td>92.97</td>
      <td>14.51</td>
      <td>63.52</td>
      <td>151.60</td>
    </tr>
    <tr>
      <th>7</th>
      <td>90.38</td>
      <td>12.60</td>
      <td>67.21</td>
      <td>138.42</td>
      <td>91.98</td>
      <td>13.67</td>
      <td>67.21</td>
      <td>149.60</td>
      <td>88.83</td>
      <td>11.73</td>
      <td>67.21</td>
      <td>133.82</td>
      <td>90.26</td>
      <td>12.58</td>
      <td>67.21</td>
      <td>139.54</td>
    </tr>
    <tr>
      <th>8</th>
      <td>96.51</td>
      <td>16.22</td>
      <td>68.05</td>
      <td>212.22</td>
      <td>98.62</td>
      <td>17.98</td>
      <td>68.05</td>
      <td>212.22</td>
      <td>94.35</td>
      <td>14.24</td>
      <td>68.05</td>
      <td>148.68</td>
      <td>96.25</td>
      <td>15.94</td>
      <td>68.05</td>
      <td>173.32</td>
    </tr>
    <tr>
      <th>9</th>
      <td>94.68</td>
      <td>13.42</td>
      <td>67.94</td>
      <td>135.17</td>
      <td>96.61</td>
      <td>15.03</td>
      <td>67.94</td>
      <td>147.14</td>
      <td>92.80</td>
      <td>11.96</td>
      <td>67.94</td>
      <td>128.46</td>
      <td>94.34</td>
      <td>13.17</td>
      <td>67.94</td>
      <td>138.93</td>
    </tr>
    <tr>
      <th>10</th>
      <td>97.90</td>
      <td>13.67</td>
      <td>64.97</td>
      <td>149.60</td>
      <td>99.87</td>
      <td>14.89</td>
      <td>64.97</td>
      <td>154.99</td>
      <td>96.14</td>
      <td>12.92</td>
      <td>64.97</td>
      <td>144.55</td>
      <td>97.72</td>
      <td>13.82</td>
      <td>64.97</td>
      <td>152.01</td>
    </tr>
    <tr>
      <th>11</th>
      <td>95.01</td>
      <td>14.56</td>
      <td>63.77</td>
      <td>142.68</td>
      <td>97.00</td>
      <td>16.23</td>
      <td>63.77</td>
      <td>161.76</td>
      <td>93.09</td>
      <td>13.45</td>
      <td>63.77</td>
      <td>140.44</td>
      <td>94.79</td>
      <td>14.80</td>
      <td>63.77</td>
      <td>149.74</td>
    </tr>
    <tr>
      <th>12</th>
      <td>93.32</td>
      <td>14.62</td>
      <td>59.31</td>
      <td>151.35</td>
      <td>95.30</td>
      <td>16.18</td>
      <td>62.71</td>
      <td>168.37</td>
      <td>91.68</td>
      <td>13.33</td>
      <td>59.31</td>
      <td>144.19</td>
      <td>93.35</td>
      <td>14.67</td>
      <td>62.71</td>
      <td>156.10</td>
    </tr>
  </tbody>
</table>
</div>


### Deciles - VVIX

Here are the levels for each decile, for the full dataset:


```python
vvix_deciles = vvix.quantile(np.arange(0, 1.1, 0.1))
display(vvix_deciles)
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
      <th>Close</th>
      <th>High</th>
      <th>Low</th>
      <th>Open</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0.00</th>
      <td>59.74</td>
      <td>59.74</td>
      <td>59.31</td>
      <td>59.31</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>76.43</td>
      <td>76.68</td>
      <td>75.90</td>
      <td>76.46</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>81.21</td>
      <td>82.10</td>
      <td>80.38</td>
      <td>81.35</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>84.60</td>
      <td>85.97</td>
      <td>83.69</td>
      <td>84.99</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>87.86</td>
      <td>89.43</td>
      <td>86.85</td>
      <td>88.23</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>91.25</td>
      <td>93.10</td>
      <td>90.02</td>
      <td>91.60</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>94.85</td>
      <td>97.23</td>
      <td>93.47</td>
      <td>95.08</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>99.44</td>
      <td>102.02</td>
      <td>97.70</td>
      <td>99.64</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>106.12</td>
      <td>109.72</td>
      <td>103.76</td>
      <td>106.53</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>115.42</td>
      <td>119.07</td>
      <td>112.38</td>
      <td>115.54</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>207.59</td>
      <td>212.22</td>
      <td>187.27</td>
      <td>212.22</td>
    </tr>
  </tbody>
</table>
</div>


## Plots - VVIX

### Histogram Distribution - VVIX

A quick histogram gives us the distribution for the entire dataset, along with the levels for the mean minus 1 standard deviation, mean, mean plus 1 standard deviation, mean plus 2 standard deviations, mean plus 3 standard deviations, and mean plus 4 standard deviations:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_75_0.png)
    


### Historical Data - VVIX

Here's two plots for the dataset. The first covers 2007 - 2016, and the second 2017 - Present. This is the daily high level:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_78_0.png)
    



```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_79_0.png)
    


### Stats By Year - VVIX

Here's the plot for the mean OHLC values for the VVIX by year:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_82_0.png)
    


### Stats By Month - VVIX

Here's the plot for the mean OHLC values for the VVIX by month:


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_85_0.png)
    


## Data Overview (VIX/VVIX)

With both datasets loaded, we can also look at the ratio of the VIX to the VVIX. Merging the two datasets on date and dividing the VIX by the VVIX gives a ratio for each of the open, high, low, and close levels.

### Merge VIX & VVIX Data


```python
# Merge VIX and VVIX dataframes on Date
vix_over_vvix = pd.merge(vix, vvix, left_index=True, right_index=True, suffixes=('_VIX', '_VVIX'))

# Calc VIX/VVIX ratios
vix_over_vvix['Close_VIX_to_VVIX_Ratio'] = vix_over_vvix['Close_VIX'] / vix_over_vvix['Close_VVIX']
vix_over_vvix['High_VIX_to_VVIX_Ratio'] = vix_over_vvix['High_VIX'] / vix_over_vvix['High_VVIX']
vix_over_vvix['Low_VIX_to_VVIX_Ratio'] = vix_over_vvix['Low_VIX'] / vix_over_vvix['Low_VVIX']
vix_over_vvix['Open_VIX_to_VVIX_Ratio'] = vix_over_vvix['Open_VIX'] / vix_over_vvix['Open_VVIX']

# Drop VIX and VVIX columns, keep only ratio columns
vix_over_vvix = vix_over_vvix[['Close_VIX_to_VVIX_Ratio', 'High_VIX_to_VVIX_Ratio', 'Low_VIX_to_VVIX_Ratio', 'Open_VIX_to_VVIX_Ratio']]
```

### DataFrame Info - VIX/VVIX


```python
df_info(vix_over_vvix)
```

    The columns, shape, and data types are:
    <class 'pandas.DataFrame'>
    DatetimeIndex: 5003 entries, 2007-01-03 to 2026-12-03
    Data columns (total 4 columns):
     #   Column                   Non-Null Count  Dtype  
    ---  ------                   --------------  -----  
     0   Close_VIX_to_VVIX_Ratio  5003 non-null   float64
     1   High_VIX_to_VVIX_Ratio   5003 non-null   float64
     2   Low_VIX_to_VVIX_Ratio    5003 non-null   float64
     3   Open_VIX_to_VVIX_Ratio   5003 non-null   float64
    dtypes: float64(4)
    memory usage: 195.4 KB
    None
    The first 5 rows are:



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
      <th>Close_VIX_to_VVIX_Ratio</th>
      <th>High_VIX_to_VVIX_Ratio</th>
      <th>Low_VIX_to_VVIX_Ratio</th>
      <th>Open_VIX_to_VVIX_Ratio</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2007-01-03</th>
      <td>0.14</td>
      <td>0.15</td>
      <td>0.13</td>
      <td>0.14</td>
    </tr>
    <tr>
      <th>2007-01-04</th>
      <td>0.13</td>
      <td>0.14</td>
      <td>0.13</td>
      <td>0.14</td>
    </tr>
    <tr>
      <th>2007-01-05</th>
      <td>0.13</td>
      <td>0.14</td>
      <td>0.13</td>
      <td>0.13</td>
    </tr>
    <tr>
      <th>2007-01-08</th>
      <td>0.13</td>
      <td>0.14</td>
      <td>0.13</td>
      <td>0.14</td>
    </tr>
    <tr>
      <th>2007-01-09</th>
      <td>0.13</td>
      <td>0.13</td>
      <td>0.13</td>
      <td>0.13</td>
    </tr>
  </tbody>
</table>
</div>


    The last 5 rows are:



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
      <th>Close_VIX_to_VVIX_Ratio</th>
      <th>High_VIX_to_VVIX_Ratio</th>
      <th>Low_VIX_to_VVIX_Ratio</th>
      <th>Open_VIX_to_VVIX_Ratio</th>
    </tr>
    <tr>
      <th>Date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2026-11-27</th>
      <td>0.22</td>
      <td>0.24</td>
      <td>0.22</td>
      <td>0.22</td>
    </tr>
    <tr>
      <th>2026-11-30</th>
      <td>0.22</td>
      <td>0.22</td>
      <td>0.21</td>
      <td>0.22</td>
    </tr>
    <tr>
      <th>2026-12-01</th>
      <td>0.21</td>
      <td>0.22</td>
      <td>0.21</td>
      <td>0.22</td>
    </tr>
    <tr>
      <th>2026-12-02</th>
      <td>0.21</td>
      <td>0.21</td>
      <td>0.21</td>
      <td>0.21</td>
    </tr>
    <tr>
      <th>2026-12-03</th>
      <td>0.21</td>
      <td>0.24</td>
      <td>0.21</td>
      <td>0.21</td>
    </tr>
  </tbody>
</table>
</div>


### Statistics - VIX/VVIX


```python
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
      <th>Close_VIX_to_VVIX_Ratio</th>
      <th>High_VIX_to_VVIX_Ratio</th>
      <th>Low_VIX_to_VVIX_Ratio</th>
      <th>Open_VIX_to_VVIX_Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>count</th>
      <td>5003.00</td>
      <td>5003.00</td>
      <td>5003.00</td>
      <td>5003.00</td>
    </tr>
    <tr>
      <th>mean</th>
      <td>0.21</td>
      <td>0.22</td>
      <td>0.21</td>
      <td>0.21</td>
    </tr>
    <tr>
      <th>std</th>
      <td>0.08</td>
      <td>0.09</td>
      <td>0.08</td>
      <td>0.09</td>
    </tr>
    <tr>
      <th>min</th>
      <td>0.10</td>
      <td>0.10</td>
      <td>0.10</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>25%</th>
      <td>0.16</td>
      <td>0.17</td>
      <td>0.16</td>
      <td>0.16</td>
    </tr>
    <tr>
      <th>50%</th>
      <td>0.18</td>
      <td>0.19</td>
      <td>0.18</td>
      <td>0.19</td>
    </tr>
    <tr>
      <th>75%</th>
      <td>0.24</td>
      <td>0.25</td>
      <td>0.23</td>
      <td>0.24</td>
    </tr>
    <tr>
      <th>max</th>
      <td>0.76</td>
      <td>0.81</td>
      <td>0.72</td>
      <td>0.81</td>
    </tr>
    <tr>
      <th>mean + -1 std</th>
      <td>0.13</td>
      <td>0.13</td>
      <td>0.12</td>
      <td>0.13</td>
    </tr>
    <tr>
      <th>mean + 0 std</th>
      <td>0.21</td>
      <td>0.22</td>
      <td>0.21</td>
      <td>0.21</td>
    </tr>
    <tr>
      <th>mean + 1 std</th>
      <td>0.30</td>
      <td>0.31</td>
      <td>0.29</td>
      <td>0.30</td>
    </tr>
    <tr>
      <th>mean + 2 std</th>
      <td>0.38</td>
      <td>0.40</td>
      <td>0.37</td>
      <td>0.38</td>
    </tr>
    <tr>
      <th>mean + 3 std</th>
      <td>0.46</td>
      <td>0.49</td>
      <td>0.45</td>
      <td>0.47</td>
    </tr>
    <tr>
      <th>mean + 4 std</th>
      <td>0.55</td>
      <td>0.58</td>
      <td>0.53</td>
      <td>0.56</td>
    </tr>
    <tr>
      <th>mean + 5 std</th>
      <td>0.63</td>
      <td>0.67</td>
      <td>0.61</td>
      <td>0.64</td>
    </tr>
  </tbody>
</table>
</div>


### Deciles - VIX/VVIX


```python
vix_over_vvix_deciles = vix_over_vvix.quantile(np.arange(0, 1.1, 0.1))
display(vix_over_vvix_deciles)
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
      <th>Close_VIX_to_VVIX_Ratio</th>
      <th>High_VIX_to_VVIX_Ratio</th>
      <th>Low_VIX_to_VVIX_Ratio</th>
      <th>Open_VIX_to_VVIX_Ratio</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0.00</th>
      <td>0.10</td>
      <td>0.10</td>
      <td>0.10</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>0.10</th>
      <td>0.14</td>
      <td>0.15</td>
      <td>0.14</td>
      <td>0.14</td>
    </tr>
    <tr>
      <th>0.20</th>
      <td>0.16</td>
      <td>0.16</td>
      <td>0.15</td>
      <td>0.16</td>
    </tr>
    <tr>
      <th>0.30</th>
      <td>0.17</td>
      <td>0.17</td>
      <td>0.16</td>
      <td>0.17</td>
    </tr>
    <tr>
      <th>0.40</th>
      <td>0.17</td>
      <td>0.18</td>
      <td>0.17</td>
      <td>0.18</td>
    </tr>
    <tr>
      <th>0.50</th>
      <td>0.18</td>
      <td>0.19</td>
      <td>0.18</td>
      <td>0.19</td>
    </tr>
    <tr>
      <th>0.60</th>
      <td>0.20</td>
      <td>0.20</td>
      <td>0.19</td>
      <td>0.20</td>
    </tr>
    <tr>
      <th>0.70</th>
      <td>0.22</td>
      <td>0.23</td>
      <td>0.21</td>
      <td>0.22</td>
    </tr>
    <tr>
      <th>0.80</th>
      <td>0.26</td>
      <td>0.27</td>
      <td>0.25</td>
      <td>0.26</td>
    </tr>
    <tr>
      <th>0.90</th>
      <td>0.31</td>
      <td>0.33</td>
      <td>0.30</td>
      <td>0.31</td>
    </tr>
    <tr>
      <th>1.00</th>
      <td>0.76</td>
      <td>0.81</td>
      <td>0.72</td>
      <td>0.81</td>
    </tr>
  </tbody>
</table>
</div>


## Plots - VIX/VVIX

### Histogram Distribution - VIX/VVIX


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_98_0.png)
    


### Historical Data - VIX/VVIX


```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_100_0.png)
    



```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_101_0.png)
    



```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_102_0.png)
    



```python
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
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_103_0.png)
    


## Time Between Levels

Another way to look at the VIX is how long it takes to move from one level to another. The `compute_waits` function below finds every day where the daily high meets a starting condition (for example, a high at or below 15), and then measures the number of trading days and calendar days until the daily high next meets an ending condition (for example, a high at or above 20).


```python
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
```

When the daily high is at or below 15, how long until the next daily high at or above 20?


```python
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
      <th>date_a</th>
      <th>high_at_a</th>
      <th>date_b</th>
      <th>high_at_b</th>
      <th>wait_trading_days</th>
      <th>wait_calendar_days</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1990-06-21</td>
      <td>14.72</td>
      <td>1990-07-23</td>
      <td>23.68</td>
      <td>21</td>
      <td>32</td>
    </tr>
    <tr>
      <th>1</th>
      <td>1991-03-14</td>
      <td>14.94</td>
      <td>1991-04-09</td>
      <td>20.12</td>
      <td>17</td>
      <td>26</td>
    </tr>
    <tr>
      <th>2</th>
      <td>1991-03-15</td>
      <td>14.90</td>
      <td>1991-04-09</td>
      <td>20.12</td>
      <td>16</td>
      <td>25</td>
    </tr>
    <tr>
      <th>3</th>
      <td>1991-08-13</td>
      <td>14.73</td>
      <td>1991-08-19</td>
      <td>21.19</td>
      <td>4</td>
      <td>6</td>
    </tr>
    <tr>
      <th>4</th>
      <td>1991-08-22</td>
      <td>14.59</td>
      <td>1991-11-15</td>
      <td>21.18</td>
      <td>60</td>
      <td>85</td>
    </tr>
    <tr>
      <th>...</th>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
    </tr>
    <tr>
      <th>2535</th>
      <td>2026-08-13</td>
      <td>14.80</td>
      <td>2026-10-16</td>
      <td>22.31</td>
      <td>46</td>
      <td>64</td>
    </tr>
    <tr>
      <th>2536</th>
      <td>2026-08-14</td>
      <td>14.72</td>
      <td>2026-10-16</td>
      <td>22.31</td>
      <td>45</td>
      <td>63</td>
    </tr>
    <tr>
      <th>2537</th>
      <td>2026-08-28</td>
      <td>14.84</td>
      <td>2026-10-16</td>
      <td>22.31</td>
      <td>35</td>
      <td>49</td>
    </tr>
    <tr>
      <th>2538</th>
      <td>2026-09-04</td>
      <td>14.58</td>
      <td>2026-10-16</td>
      <td>22.31</td>
      <td>30</td>
      <td>42</td>
    </tr>
    <tr>
      <th>2539</th>
      <td>2026-09-22</td>
      <td>14.95</td>
      <td>2026-10-16</td>
      <td>22.31</td>
      <td>18</td>
      <td>24</td>
    </tr>
  </tbody>
</table>
<p>2540 rows × 6 columns</p>
</div>


Here's the distribution of those wait times, in trading days:


```python
# Plot histogram for wait times
plt.figure(figsize=(10, 6))
plt.hist(res_lt15_to_gt20['wait_trading_days'].dropna(), bins=200, alpha=0.5, label='LT 15 to GT 20')
plt.xlabel('Days')
plt.ylabel('Frequency')
plt.title('Wait Times for VIX Highs')
plt.legend()
plt.show()
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_110_0.png)
    


The empirical cumulative distribution function (CDF) of the wait times gives the probability that the wait is less than or equal to a given number of trading days:


```python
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
```


```python
cdf_df = compute_wait_cdf(
    waits_df=res_lt15_to_gt20,
    column="wait_trading_days",
)

display(cdf_df)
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
      <th>wait</th>
      <th>count</th>
      <th>cdf</th>
      <th>ccdf</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1</td>
      <td>1</td>
      <td>0.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>1</th>
      <td>2</td>
      <td>7</td>
      <td>0.00</td>
      <td>1.00</td>
    </tr>
    <tr>
      <th>2</th>
      <td>3</td>
      <td>11</td>
      <td>0.01</td>
      <td>0.99</td>
    </tr>
    <tr>
      <th>3</th>
      <td>4</td>
      <td>15</td>
      <td>0.01</td>
      <td>0.99</td>
    </tr>
    <tr>
      <th>4</th>
      <td>5</td>
      <td>15</td>
      <td>0.02</td>
      <td>0.98</td>
    </tr>
    <tr>
      <th>...</th>
      <td>...</td>
      <td>...</td>
      <td>...</td>
      <td>...</td>
    </tr>
    <tr>
      <th>461</th>
      <td>472</td>
      <td>1</td>
      <td>1.00</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>462</th>
      <td>478</td>
      <td>1</td>
      <td>1.00</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>463</th>
      <td>479</td>
      <td>1</td>
      <td>1.00</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>464</th>
      <td>493</td>
      <td>1</td>
      <td>1.00</td>
      <td>0.00</td>
    </tr>
    <tr>
      <th>465</th>
      <td>494</td>
      <td>1</td>
      <td>1.00</td>
      <td>0.00</td>
    </tr>
  </tbody>
</table>
<p>466 rows × 4 columns</p>
</div>



```python
# Plot CDF
plt.figure(figsize=(10, 6))
plt.plot(cdf_df['wait'], cdf_df['cdf'])
plt.title('CDF of LT 15 to GT 20')
plt.xlabel('Wait')
plt.ylabel('CDF')
plt.grid()
plt.show()
```


    
![png](investigating-a-vix-trading-signal-part-1-vix-and-vvix_files/investigating-a-vix-trading-signal-part-1-vix-and-vvix_114_0.png)
    


Taking a different approach, we can compute the empirical probability that the VIX reaches a given daily high within a given number of trading days, across all starting days in the dataset. The rows of the table are the horizons (in trading days), and the columns are the threshold levels:


```python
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
```


```python
probs = empirical_hit_probabilities(
    df=vix,
    high_col="High",
    thresholds=range(15, 35),
    horizons=range(5, 101, 5),
)

display(probs)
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
      <th>15</th>
      <th>16</th>
      <th>17</th>
      <th>18</th>
      <th>19</th>
      <th>20</th>
      <th>21</th>
      <th>22</th>
      <th>23</th>
      <th>24</th>
      <th>25</th>
      <th>26</th>
      <th>27</th>
      <th>28</th>
      <th>29</th>
      <th>30</th>
      <th>31</th>
      <th>32</th>
      <th>33</th>
      <th>34</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>5</th>
      <td>0.79</td>
      <td>0.73</td>
      <td>0.66</td>
      <td>0.60</td>
      <td>0.54</td>
      <td>0.49</td>
      <td>0.44</td>
      <td>0.39</td>
      <td>0.35</td>
      <td>0.30</td>
      <td>0.26</td>
      <td>0.23</td>
      <td>0.20</td>
      <td>0.18</td>
      <td>0.16</td>
      <td>0.14</td>
      <td>0.12</td>
      <td>0.10</td>
      <td>0.09</td>
      <td>0.08</td>
    </tr>
    <tr>
      <th>10</th>
      <td>0.83</td>
      <td>0.78</td>
      <td>0.72</td>
      <td>0.65</td>
      <td>0.59</td>
      <td>0.54</td>
      <td>0.49</td>
      <td>0.43</td>
      <td>0.40</td>
      <td>0.35</td>
      <td>0.30</td>
      <td>0.27</td>
      <td>0.25</td>
      <td>0.22</td>
      <td>0.19</td>
      <td>0.17</td>
      <td>0.15</td>
      <td>0.12</td>
      <td>0.11</td>
      <td>0.10</td>
    </tr>
    <tr>
      <th>15</th>
      <td>0.86</td>
      <td>0.81</td>
      <td>0.75</td>
      <td>0.69</td>
      <td>0.63</td>
      <td>0.58</td>
      <td>0.53</td>
      <td>0.47</td>
      <td>0.43</td>
      <td>0.38</td>
      <td>0.34</td>
      <td>0.31</td>
      <td>0.28</td>
      <td>0.26</td>
      <td>0.22</td>
      <td>0.20</td>
      <td>0.17</td>
      <td>0.15</td>
      <td>0.13</td>
      <td>0.12</td>
    </tr>
    <tr>
      <th>20</th>
      <td>0.88</td>
      <td>0.84</td>
      <td>0.78</td>
      <td>0.72</td>
      <td>0.66</td>
      <td>0.61</td>
      <td>0.56</td>
      <td>0.50</td>
      <td>0.46</td>
      <td>0.41</td>
      <td>0.37</td>
      <td>0.33</td>
      <td>0.31</td>
      <td>0.28</td>
      <td>0.25</td>
      <td>0.22</td>
      <td>0.19</td>
      <td>0.16</td>
      <td>0.15</td>
      <td>0.14</td>
    </tr>
    <tr>
      <th>25</th>
      <td>0.90</td>
      <td>0.86</td>
      <td>0.80</td>
      <td>0.74</td>
      <td>0.68</td>
      <td>0.63</td>
      <td>0.59</td>
      <td>0.52</td>
      <td>0.49</td>
      <td>0.43</td>
      <td>0.39</td>
      <td>0.36</td>
      <td>0.34</td>
      <td>0.31</td>
      <td>0.27</td>
      <td>0.24</td>
      <td>0.22</td>
      <td>0.18</td>
      <td>0.17</td>
      <td>0.15</td>
    </tr>
    <tr>
      <th>30</th>
      <td>0.91</td>
      <td>0.88</td>
      <td>0.82</td>
      <td>0.76</td>
      <td>0.71</td>
      <td>0.66</td>
      <td>0.62</td>
      <td>0.54</td>
      <td>0.51</td>
      <td>0.45</td>
      <td>0.42</td>
      <td>0.38</td>
      <td>0.36</td>
      <td>0.33</td>
      <td>0.29</td>
      <td>0.26</td>
      <td>0.23</td>
      <td>0.20</td>
      <td>0.19</td>
      <td>0.17</td>
    </tr>
    <tr>
      <th>35</th>
      <td>0.92</td>
      <td>0.89</td>
      <td>0.83</td>
      <td>0.78</td>
      <td>0.73</td>
      <td>0.68</td>
      <td>0.64</td>
      <td>0.57</td>
      <td>0.53</td>
      <td>0.47</td>
      <td>0.44</td>
      <td>0.41</td>
      <td>0.38</td>
      <td>0.35</td>
      <td>0.31</td>
      <td>0.28</td>
      <td>0.25</td>
      <td>0.22</td>
      <td>0.20</td>
      <td>0.19</td>
    </tr>
    <tr>
      <th>40</th>
      <td>0.93</td>
      <td>0.90</td>
      <td>0.85</td>
      <td>0.79</td>
      <td>0.74</td>
      <td>0.70</td>
      <td>0.66</td>
      <td>0.58</td>
      <td>0.55</td>
      <td>0.49</td>
      <td>0.45</td>
      <td>0.42</td>
      <td>0.40</td>
      <td>0.37</td>
      <td>0.32</td>
      <td>0.29</td>
      <td>0.27</td>
      <td>0.23</td>
      <td>0.22</td>
      <td>0.20</td>
    </tr>
    <tr>
      <th>45</th>
      <td>0.94</td>
      <td>0.91</td>
      <td>0.86</td>
      <td>0.81</td>
      <td>0.76</td>
      <td>0.71</td>
      <td>0.68</td>
      <td>0.60</td>
      <td>0.57</td>
      <td>0.50</td>
      <td>0.47</td>
      <td>0.44</td>
      <td>0.42</td>
      <td>0.39</td>
      <td>0.34</td>
      <td>0.31</td>
      <td>0.28</td>
      <td>0.25</td>
      <td>0.23</td>
      <td>0.21</td>
    </tr>
    <tr>
      <th>50</th>
      <td>0.94</td>
      <td>0.92</td>
      <td>0.87</td>
      <td>0.82</td>
      <td>0.77</td>
      <td>0.73</td>
      <td>0.69</td>
      <td>0.62</td>
      <td>0.59</td>
      <td>0.52</td>
      <td>0.49</td>
      <td>0.46</td>
      <td>0.44</td>
      <td>0.41</td>
      <td>0.36</td>
      <td>0.32</td>
      <td>0.30</td>
      <td>0.26</td>
      <td>0.24</td>
      <td>0.23</td>
    </tr>
    <tr>
      <th>55</th>
      <td>0.95</td>
      <td>0.93</td>
      <td>0.88</td>
      <td>0.83</td>
      <td>0.79</td>
      <td>0.74</td>
      <td>0.71</td>
      <td>0.63</td>
      <td>0.60</td>
      <td>0.53</td>
      <td>0.50</td>
      <td>0.47</td>
      <td>0.45</td>
      <td>0.42</td>
      <td>0.37</td>
      <td>0.34</td>
      <td>0.31</td>
      <td>0.28</td>
      <td>0.26</td>
      <td>0.24</td>
    </tr>
    <tr>
      <th>60</th>
      <td>0.95</td>
      <td>0.93</td>
      <td>0.89</td>
      <td>0.84</td>
      <td>0.80</td>
      <td>0.76</td>
      <td>0.73</td>
      <td>0.64</td>
      <td>0.62</td>
      <td>0.54</td>
      <td>0.51</td>
      <td>0.49</td>
      <td>0.47</td>
      <td>0.43</td>
      <td>0.38</td>
      <td>0.35</td>
      <td>0.33</td>
      <td>0.29</td>
      <td>0.27</td>
      <td>0.25</td>
    </tr>
    <tr>
      <th>65</th>
      <td>0.96</td>
      <td>0.94</td>
      <td>0.89</td>
      <td>0.85</td>
      <td>0.81</td>
      <td>0.77</td>
      <td>0.74</td>
      <td>0.66</td>
      <td>0.63</td>
      <td>0.55</td>
      <td>0.53</td>
      <td>0.50</td>
      <td>0.48</td>
      <td>0.45</td>
      <td>0.40</td>
      <td>0.37</td>
      <td>0.34</td>
      <td>0.30</td>
      <td>0.28</td>
      <td>0.27</td>
    </tr>
    <tr>
      <th>70</th>
      <td>0.96</td>
      <td>0.95</td>
      <td>0.90</td>
      <td>0.86</td>
      <td>0.82</td>
      <td>0.78</td>
      <td>0.76</td>
      <td>0.67</td>
      <td>0.64</td>
      <td>0.56</td>
      <td>0.54</td>
      <td>0.51</td>
      <td>0.50</td>
      <td>0.46</td>
      <td>0.41</td>
      <td>0.38</td>
      <td>0.35</td>
      <td>0.31</td>
      <td>0.29</td>
      <td>0.28</td>
    </tr>
    <tr>
      <th>75</th>
      <td>0.97</td>
      <td>0.95</td>
      <td>0.91</td>
      <td>0.86</td>
      <td>0.83</td>
      <td>0.79</td>
      <td>0.77</td>
      <td>0.68</td>
      <td>0.65</td>
      <td>0.57</td>
      <td>0.55</td>
      <td>0.53</td>
      <td>0.51</td>
      <td>0.47</td>
      <td>0.42</td>
      <td>0.40</td>
      <td>0.36</td>
      <td>0.32</td>
      <td>0.30</td>
      <td>0.29</td>
    </tr>
    <tr>
      <th>80</th>
      <td>0.97</td>
      <td>0.96</td>
      <td>0.91</td>
      <td>0.87</td>
      <td>0.84</td>
      <td>0.80</td>
      <td>0.78</td>
      <td>0.69</td>
      <td>0.66</td>
      <td>0.58</td>
      <td>0.56</td>
      <td>0.54</td>
      <td>0.52</td>
      <td>0.48</td>
      <td>0.43</td>
      <td>0.41</td>
      <td>0.38</td>
      <td>0.34</td>
      <td>0.32</td>
      <td>0.30</td>
    </tr>
    <tr>
      <th>85</th>
      <td>0.97</td>
      <td>0.96</td>
      <td>0.92</td>
      <td>0.87</td>
      <td>0.85</td>
      <td>0.81</td>
      <td>0.79</td>
      <td>0.70</td>
      <td>0.67</td>
      <td>0.59</td>
      <td>0.57</td>
      <td>0.55</td>
      <td>0.53</td>
      <td>0.49</td>
      <td>0.44</td>
      <td>0.42</td>
      <td>0.39</td>
      <td>0.35</td>
      <td>0.33</td>
      <td>0.31</td>
    </tr>
    <tr>
      <th>90</th>
      <td>0.98</td>
      <td>0.96</td>
      <td>0.92</td>
      <td>0.88</td>
      <td>0.85</td>
      <td>0.82</td>
      <td>0.80</td>
      <td>0.71</td>
      <td>0.68</td>
      <td>0.60</td>
      <td>0.58</td>
      <td>0.56</td>
      <td>0.54</td>
      <td>0.50</td>
      <td>0.45</td>
      <td>0.43</td>
      <td>0.40</td>
      <td>0.36</td>
      <td>0.34</td>
      <td>0.32</td>
    </tr>
    <tr>
      <th>95</th>
      <td>0.98</td>
      <td>0.97</td>
      <td>0.93</td>
      <td>0.89</td>
      <td>0.86</td>
      <td>0.82</td>
      <td>0.81</td>
      <td>0.71</td>
      <td>0.69</td>
      <td>0.61</td>
      <td>0.59</td>
      <td>0.57</td>
      <td>0.55</td>
      <td>0.51</td>
      <td>0.46</td>
      <td>0.45</td>
      <td>0.41</td>
      <td>0.37</td>
      <td>0.35</td>
      <td>0.33</td>
    </tr>
    <tr>
      <th>100</th>
      <td>0.98</td>
      <td>0.97</td>
      <td>0.93</td>
      <td>0.89</td>
      <td>0.86</td>
      <td>0.83</td>
      <td>0.82</td>
      <td>0.72</td>
      <td>0.70</td>
      <td>0.62</td>
      <td>0.60</td>
      <td>0.58</td>
      <td>0.56</td>
      <td>0.52</td>
      <td>0.47</td>
      <td>0.46</td>
      <td>0.43</td>
      <td>0.38</td>
      <td>0.36</td>
      <td>0.35</td>
    </tr>
  </tbody>
</table>
</div>


Finally, we can condition those probabilities on the current level of the VIX. Instead of using every day in the dataset as a starting point, `conditional_hit_probabilities` only uses the days where the daily high was within a tolerance of a given level:


```python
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
```

Using the previous trading day's high as an example:


```python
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
```


    Close   18.38
    High    19.93
    Low     18.19
    Open    19.86
    Name: 2026-12-02 00:00:00, dtype: float64



    np.float64(19.93000030517578)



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
      <th>15</th>
      <th>16</th>
      <th>17</th>
      <th>18</th>
      <th>19</th>
      <th>20</th>
      <th>21</th>
      <th>22</th>
      <th>23</th>
      <th>24</th>
      <th>25</th>
      <th>26</th>
      <th>27</th>
      <th>28</th>
      <th>29</th>
      <th>30</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>5</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.99</td>
      <td>0.91</td>
      <td>0.74</td>
      <td>0.49</td>
      <td>0.28</td>
      <td>0.21</td>
      <td>0.13</td>
      <td>0.09</td>
      <td>0.06</td>
      <td>0.04</td>
      <td>0.03</td>
      <td>0.01</td>
      <td>0.01</td>
    </tr>
    <tr>
      <th>10</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.96</td>
      <td>0.85</td>
      <td>0.64</td>
      <td>0.41</td>
      <td>0.32</td>
      <td>0.21</td>
      <td>0.14</td>
      <td>0.08</td>
      <td>0.05</td>
      <td>0.04</td>
      <td>0.02</td>
      <td>0.02</td>
    </tr>
    <tr>
      <th>15</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.97</td>
      <td>0.88</td>
      <td>0.72</td>
      <td>0.52</td>
      <td>0.42</td>
      <td>0.28</td>
      <td>0.19</td>
      <td>0.14</td>
      <td>0.10</td>
      <td>0.08</td>
      <td>0.04</td>
      <td>0.04</td>
    </tr>
    <tr>
      <th>20</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.97</td>
      <td>0.90</td>
      <td>0.80</td>
      <td>0.60</td>
      <td>0.49</td>
      <td>0.34</td>
      <td>0.23</td>
      <td>0.21</td>
      <td>0.18</td>
      <td>0.14</td>
      <td>0.09</td>
      <td>0.07</td>
    </tr>
    <tr>
      <th>25</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.97</td>
      <td>0.91</td>
      <td>0.83</td>
      <td>0.64</td>
      <td>0.55</td>
      <td>0.40</td>
      <td>0.28</td>
      <td>0.25</td>
      <td>0.22</td>
      <td>0.18</td>
      <td>0.15</td>
      <td>0.12</td>
    </tr>
    <tr>
      <th>30</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.98</td>
      <td>0.91</td>
      <td>0.83</td>
      <td>0.65</td>
      <td>0.57</td>
      <td>0.42</td>
      <td>0.31</td>
      <td>0.28</td>
      <td>0.24</td>
      <td>0.20</td>
      <td>0.17</td>
      <td>0.14</td>
    </tr>
    <tr>
      <th>35</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.98</td>
      <td>0.92</td>
      <td>0.85</td>
      <td>0.68</td>
      <td>0.61</td>
      <td>0.44</td>
      <td>0.36</td>
      <td>0.33</td>
      <td>0.29</td>
      <td>0.24</td>
      <td>0.20</td>
      <td>0.17</td>
    </tr>
    <tr>
      <th>40</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.98</td>
      <td>0.93</td>
      <td>0.85</td>
      <td>0.70</td>
      <td>0.63</td>
      <td>0.45</td>
      <td>0.39</td>
      <td>0.36</td>
      <td>0.33</td>
      <td>0.26</td>
      <td>0.22</td>
      <td>0.18</td>
    </tr>
    <tr>
      <th>45</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.98</td>
      <td>0.93</td>
      <td>0.86</td>
      <td>0.73</td>
      <td>0.65</td>
      <td>0.48</td>
      <td>0.42</td>
      <td>0.40</td>
      <td>0.37</td>
      <td>0.28</td>
      <td>0.24</td>
      <td>0.19</td>
    </tr>
    <tr>
      <th>50</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.98</td>
      <td>0.94</td>
      <td>0.88</td>
      <td>0.76</td>
      <td>0.67</td>
      <td>0.48</td>
      <td>0.43</td>
      <td>0.42</td>
      <td>0.40</td>
      <td>0.31</td>
      <td>0.26</td>
      <td>0.22</td>
    </tr>
    <tr>
      <th>55</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.98</td>
      <td>0.94</td>
      <td>0.88</td>
      <td>0.78</td>
      <td>0.71</td>
      <td>0.51</td>
      <td>0.46</td>
      <td>0.43</td>
      <td>0.41</td>
      <td>0.33</td>
      <td>0.28</td>
      <td>0.25</td>
    </tr>
    <tr>
      <th>60</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.99</td>
      <td>0.94</td>
      <td>0.89</td>
      <td>0.79</td>
      <td>0.74</td>
      <td>0.53</td>
      <td>0.48</td>
      <td>0.47</td>
      <td>0.43</td>
      <td>0.35</td>
      <td>0.31</td>
      <td>0.28</td>
    </tr>
    <tr>
      <th>65</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.99</td>
      <td>0.95</td>
      <td>0.90</td>
      <td>0.80</td>
      <td>0.75</td>
      <td>0.53</td>
      <td>0.48</td>
      <td>0.48</td>
      <td>0.46</td>
      <td>0.37</td>
      <td>0.33</td>
      <td>0.29</td>
    </tr>
    <tr>
      <th>70</th>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>1.00</td>
      <td>0.99</td>
      <td>0.96</td>
      <td>0.91</td>
      <td>0.80</td>
      <td>0.78</td>
      <td>0.55</td>
      <td>0.50</td>
      <td>0.48</td>
      <td>0.46</td>
      <td>0.37</td>
      <td>0.33</td>
      <td>0.30</td>
    </tr>
  </tbody>
</table>
</div>


## References

1. https://www.cboe.com/tradable_products/vix/
2. https://github.com/ranaroussi/yfinance

## Code

{{< post-files >}}
