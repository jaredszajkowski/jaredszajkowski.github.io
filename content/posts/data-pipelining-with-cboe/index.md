---
title: Data Pipelining With Cboe
description: Downloading daily VIX futures contract and volatility index history from Cboe.
summary: Downloading daily VIX futures contract and volatility index history from Cboe.
slug: data-pipelining-with-cboe
date: 2026-12-07 00:00:01+0000
draft: false
topics: [
    "Cboe",
    "VIX",
    "Pandas",
    "Python",
]
---

## Introduction

This post is the third in the series of data pipelining. The first, [Coinbase](/posts/data-pipelining-with-coinbase/), and second, [Polygon](/posts/data-pipelining-with-polygon/), covered crypto assets and equities, etfs, indices, futures, and options respectively. This one covers volatility, specifically the data available from [Cboe](https://www.cboe.com), and includes daily history for VIX futures contracts and for several volatility indices.

Pulling data from Cboe is simpler than either Coinbase or Polygon. There is no API key and no rate limit tier, and the data comes as plain CSV files rather than JSON responses that have to be parsed and reassembled into dataframes. Cboe does reject requests that don't carry a browser-like `User-Agent` header, returning a 403 or 404 page, so every request sends a header.

The files are saved exactly as Cboe provides them, but there are two checks that are performed before they are saved:

* Each response must start with the expected CSV header, so an error page is never saved as data.
* Each file is written to a temporary `.tmp` file and then moved into place with `os.replace`, so a failed write never leaves a partial file on disk.

Any failure raises an exception immediately rather than logging and moving on. Files already saved are kept, so re-running after a failure picks up where the failed run stopped.

Following the same convention as the Polygon functions, `cboe_pull_futures_data` handles futures contracts, with pre-2013 and post-2013 handled separately, and `cboe_pull_index_data` handles the indices. `cboe_process_data` incorporates both together to allow for simple updating of the entire dataset.

## Python Imports


```python
import pandas as pd
import sys

from IPython.display import Markdown, display
from pathlib import Path

src_directory = str(Path.cwd().parents[2] / "src")
if src_directory not in sys.path:
    sys.path.append(src_directory)

from settings import config

DATA_DIR = config("DATA_DIR")
SOURCE_DIR = config("SOURCE_DIR")
```

## Python Functions

Here are the modules needed for this project:

* [cboe_pull_futures_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_pull_futures_data): Download the daily history CSV for each contract of a Cboe futures root. The module holds `cboe_pull_futures_data_post_2013` and `cboe_pull_futures_data_pre_2013`, along with the helpers that build their contract lists, `cboe_fetch_futures_contract_list_post_2013` and `cboe_fetch_futures_contract_list_pre_2013`.
* [cboe_pull_index_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_pull_index_data): Download the full daily history CSV for each Cboe index.
* [cboe_process_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_process_data): Run the futures and index pulls for a configured set of futures roots and index symbols.

The post also uses `extract_python_source` to quote the functions in `cboe_process_data` below, so the code shown always matches the current source.


```python
from cboe_pull_futures_data import (
    cboe_fetch_futures_contract_list_post_2013,
    cboe_fetch_futures_contract_list_pre_2013,
    cboe_pull_futures_data_post_2013,
    cboe_pull_futures_data_pre_2013,
)
from cboe_pull_index_data import cboe_pull_index_data
import cboe_process_data
from extract_python_source import extract_python_source
```

## Function Usage

All of the functions take the same `base_directory`, `source`, `asset_class`, and `timespan` arguments as the Polygon functions, and assemble them into a directory of the form `{base_directory}/{source}/{asset_class}/{timespan}`. Cboe only publishes daily history through these endpoints, so `timespan` is always `day` here, but it keeps the convention consistent across the different functions.

### Cboe Fetch Futures Contract List Post 2013

The Cboe Futures Exchange (CFE) [historical data page](https://www.cboe.com/us/futures/market_statistics/historical_data/) lists a download link for every contract since 2013. The page builds that list from a JSON endpoint, which this function calls directly. The endpoint groups the contracts by year, so the function flattens them into a single list sorted by expiration date.

The `duration_types` argument filters the list. `("M",)` keeps the standard monthly contracts, `("W",)` keeps the weeklies, and `None` keeps everything. An unknown root doesn't produce an error status from Cboe, just an empty list, so the function raises a `ValueError` when nothing is left after filtering. 

Each contract is a dictionary, so the list drops straight into a DataFrame. Here are the last five monthly VX contracts:


```python
contracts_post_2013 = cboe_fetch_futures_contract_list_post_2013(
    root="VX",
    duration_types=("M",),
)

display(pd.DataFrame(contracts_post_2013).tail())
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
      <th>product_display</th>
      <th>expire_date</th>
      <th>contract_dt</th>
      <th>futures_root</th>
      <th>duration_type</th>
      <th>path</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>171</th>
      <td>VX+VXT/J7</td>
      <td>2027-04-21</td>
      <td>2027-04-21</td>
      <td>VX</td>
      <td>M</td>
      <td>data/us/futures/market_statistics/historical_d...</td>
    </tr>
    <tr>
      <th>172</th>
      <td>VX+VXT/K7</td>
      <td>2027-05-18</td>
      <td>2027-05-18</td>
      <td>VX</td>
      <td>M</td>
      <td>data/us/futures/market_statistics/historical_d...</td>
    </tr>
    <tr>
      <th>173</th>
      <td>VX+VXT/M7</td>
      <td>2027-06-16</td>
      <td>2027-06-16</td>
      <td>VX</td>
      <td>M</td>
      <td>data/us/futures/market_statistics/historical_d...</td>
    </tr>
    <tr>
      <th>174</th>
      <td>VX+VXT/N7</td>
      <td>2027-07-21</td>
      <td>2027-07-21</td>
      <td>VX</td>
      <td>M</td>
      <td>data/us/futures/market_statistics/historical_d...</td>
    </tr>
    <tr>
      <th>175</th>
      <td>VX+VXT/Q7</td>
      <td>2027-08-18</td>
      <td>2027-08-18</td>
      <td>VX</td>
      <td>M</td>
      <td>data/us/futures/market_statistics/historical_d...</td>
    </tr>
  </tbody>
</table>
</div>


The `path` field is relative to the Cboe endpoint, and is what the next function downloads.

### Cboe Pull Futures Data Post 2013

This function calls the one above and downloads each contract's CSV. Once a contract has expired, its history no longer changes, so an expired contract that already has a file on disk is skipped. Open contracts, including one that expires today, are downloaded again on every run, since each trading day adds a row. Setting `force_download` downloads everything again, expired or not.

The function returns a dictionary listing the downloaded and skipped file names. Here it is for the mini VIX futures (VXM), with the files saved as:

```text
Data/Cboe/Futures/day/VXM_2027-02-17.csv
Data/Cboe/Futures/day/VXM_2027-03-17.csv
...
```

Each file is named for the contract's expiration date, so files from different roots sit side by side in the same directory.


```python
summary_post_2013 = cboe_pull_futures_data_post_2013(
    base_directory=DATA_DIR,
    root="VXM",
    source="Cboe",
    asset_class="Futures",
    timespan="day",
    duration_types=("M",),
    force_download=False,
    pause=0.5,
    verbose=False,
)

print(f"Downloaded: {len(summary_post_2013['downloaded'])}")
print(f"Skipped: {len(summary_post_2013['skipped'])}")
```

    Found 81 VXM contracts with duration types ('M',).


    Cboe data complete for VXM: 6 downloaded, 75 skipped, saved to /home/jared/Cloud_Storage/Dropbox/Websites/Data/Cboe/Futures/day.
    --------------------
    Downloaded: 6
    Skipped: 75


Here are the last five rows of the front month contract:


```python
futures_directory = Path(DATA_DIR) / "Cboe" / "Futures" / "day"

front_month = summary_post_2013["downloaded"][0]
print(front_month)

df_vxm = pd.read_csv(futures_directory / front_month)
display(df_vxm.tail())
```

    VXM_2026-12-16.csv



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
      <th>Trade Date</th>
      <th>Futures</th>
      <th>Open</th>
      <th>High</th>
      <th>Low</th>
      <th>Close</th>
      <th>Settle</th>
      <th>Change</th>
      <th>Total Volume</th>
      <th>EFP</th>
      <th>Open Interest</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>112</th>
      <td>2026-11-30</td>
      <td>Z (Dec 2026)</td>
      <td>23.00</td>
      <td>23.16</td>
      <td>21.20</td>
      <td>21.46</td>
      <td>21.4069</td>
      <td>-1.4333</td>
      <td>4853</td>
      <td>0</td>
      <td>5801</td>
    </tr>
    <tr>
      <th>113</th>
      <td>2026-12-01</td>
      <td>Z (Dec 2026)</td>
      <td>21.46</td>
      <td>21.65</td>
      <td>19.55</td>
      <td>19.66</td>
      <td>19.5987</td>
      <td>-1.8082</td>
      <td>5092</td>
      <td>0</td>
      <td>4639</td>
    </tr>
    <tr>
      <th>114</th>
      <td>2026-12-02</td>
      <td>Z (Dec 2026)</td>
      <td>19.70</td>
      <td>20.07</td>
      <td>18.95</td>
      <td>18.98</td>
      <td>18.9695</td>
      <td>-0.6292</td>
      <td>2896</td>
      <td>0</td>
      <td>3965</td>
    </tr>
    <tr>
      <th>115</th>
      <td>2026-12-03</td>
      <td>Z (Dec 2026)</td>
      <td>19.04</td>
      <td>20.86</td>
      <td>18.79</td>
      <td>19.08</td>
      <td>19.0638</td>
      <td>0.0943</td>
      <td>3959</td>
      <td>0</td>
      <td>3620</td>
    </tr>
    <tr>
      <th>116</th>
      <td>2026-12-04</td>
      <td>Z (Dec 2026)</td>
      <td>18.95</td>
      <td>20.94</td>
      <td>18.91</td>
      <td>20.73</td>
      <td>20.6876</td>
      <td>1.6238</td>
      <td>8413</td>
      <td>0</td>
      <td>4311</td>
    </tr>
  </tbody>
</table>
</div>


### Cboe Fetch Futures Contract List Pre 2013

Contracts from 2004 through 2013 aren't in the JSON endpoint. They're in a separate [settlement archive](https://www.cboe.com/markets/us/futures/market-statistics/historical-data/settlement-archive), and getting the list out of it takes a little more effort. The archive page builds its download links in the browser from a contract list embedded in one of its JavaScript files, so the page HTML on its own only shows the 2013 contracts. The function reads the page, finds the JavaScript files it loads, and searches each one for the contract list.

Those JavaScript file names are content hashes that change whenever Cboe redeploys the site, so the search runs on every call rather than using a saved file name. If no file holds the list, the function raises and says the page layout may have changed.

The archive covers several roots besides VX (for example `VM`, `GV`, `OV`, and `VXEM`), and the function keeps only the one asked for. If that root isn't in the archive, the error message lists the roots that are.

Lastly, the contracts are sorted by the month code and year in the file name (`CFE_F05_VX.csv` is January 2005) rather than by the archive's own `contract_dt` field, which is wrong for some contracts. Here are the first five VX contracts:


```python
contracts_pre_2013 = cboe_fetch_futures_contract_list_pre_2013(root="VX")

display(pd.DataFrame(contracts_pre_2013).head())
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
      <th>product_display</th>
      <th>contract_dt</th>
      <th>futures_root</th>
      <th>path</th>
      <th>url</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>VX K</td>
      <td>2004-05-01</td>
      <td>VX</td>
      <td>CFE_K04_VX.csv</td>
      <td>https://cdn.cboe.com/resources/futures/archive...</td>
    </tr>
    <tr>
      <th>1</th>
      <td>VX M</td>
      <td>2004-06-01</td>
      <td>VX</td>
      <td>CFE_M04_VX.csv</td>
      <td>https://cdn.cboe.com/resources/futures/archive...</td>
    </tr>
    <tr>
      <th>2</th>
      <td>VX N</td>
      <td>2004-07-01</td>
      <td>VX</td>
      <td>CFE_N04_VX.csv</td>
      <td>https://cdn.cboe.com/resources/futures/archive...</td>
    </tr>
    <tr>
      <th>3</th>
      <td>VX Q</td>
      <td>2004-08-01</td>
      <td>VX</td>
      <td>CFE_Q04_VX.csv</td>
      <td>https://cdn.cboe.com/resources/futures/archive...</td>
    </tr>
    <tr>
      <th>4</th>
      <td>VX U</td>
      <td>2004-09-01</td>
      <td>VX</td>
      <td>CFE_U04_VX.csv</td>
      <td>https://cdn.cboe.com/resources/futures/archive...</td>
    </tr>
  </tbody>
</table>
</div>


### Cboe Pull Futures Data Pre 2013

This one works like its 2013-onward counterpart. Every archive contract has long since expired, so any contract already on disk is skipped unless `force_download` is set. The files land in the same directory as the newer contracts, under the archive's own names:

```text
Data/Cboe/Futures/day/CFE_F05_VX.csv
Data/Cboe/Futures/day/CFE_G05_VX.csv
...
```

The header check is a little looser here, since some archive files open with a one-line disclaimer before the header. The header is accepted on either of the first two lines.


```python
summary_pre_2013 = cboe_pull_futures_data_pre_2013(
    base_directory=DATA_DIR,
    root="VX",
    source="Cboe",
    asset_class="Futures",
    timespan="day",
    force_download=False,
    pause=0.5,
    verbose=False,
)

print(f"Downloaded: {len(summary_pre_2013['downloaded'])}")
print(f"Skipped: {len(summary_pre_2013['skipped'])}")
```

    Found 112 VX contracts in the pre-2013 archive.
    Cboe archive data complete for VX: 0 downloaded, 112 skipped, saved to /home/jared/Cloud_Storage/Dropbox/Websites/Data/Cboe/Futures/day.
    --------------------
    Downloaded: 0
    Skipped: 112


Here are the first five rows of the January 2005 contract:


```python
df_vx_2005 = pd.read_csv(futures_directory / "CFE_F05_VX.csv")
display(df_vx_2005.head())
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
      <th>Trade Date</th>
      <th>Futures</th>
      <th>Open</th>
      <th>High</th>
      <th>Low</th>
      <th>Close</th>
      <th>Settle</th>
      <th>Change</th>
      <th>Total Volume</th>
      <th>EFP</th>
      <th>Open Interest</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>10/21/2004</td>
      <td>F (Jan 05)</td>
      <td>168.1</td>
      <td>168.9</td>
      <td>168.0</td>
      <td>168.5</td>
      <td>167.0</td>
      <td>167.0</td>
      <td>13</td>
      <td>0</td>
      <td>13</td>
    </tr>
    <tr>
      <th>1</th>
      <td>10/22/2004</td>
      <td>F (Jan 05)</td>
      <td>166.7</td>
      <td>170.0</td>
      <td>166.3</td>
      <td>170.0</td>
      <td>169.4</td>
      <td>2.4</td>
      <td>74</td>
      <td>0</td>
      <td>87</td>
    </tr>
    <tr>
      <th>2</th>
      <td>10/25/2004</td>
      <td>F (Jan 05)</td>
      <td>171.6</td>
      <td>171.6</td>
      <td>170.3</td>
      <td>171.2</td>
      <td>171.9</td>
      <td>2.5</td>
      <td>63</td>
      <td>0</td>
      <td>147</td>
    </tr>
    <tr>
      <th>3</th>
      <td>10/26/2004</td>
      <td>F (Jan 05)</td>
      <td>179.2</td>
      <td>179.2</td>
      <td>169.9</td>
      <td>170.0</td>
      <td>168.5</td>
      <td>-3.4</td>
      <td>13</td>
      <td>0</td>
      <td>158</td>
    </tr>
    <tr>
      <th>4</th>
      <td>10/27/2004</td>
      <td>F (Jan 05)</td>
      <td>168.5</td>
      <td>170.3</td>
      <td>168.1</td>
      <td>168.1</td>
      <td>167.6</td>
      <td>-0.9</td>
      <td>60</td>
      <td>0</td>
      <td>177</td>
    </tr>
  </tbody>
</table>
</div>


Note that the CSVs are saved raw, so any disclaimer line stays in the file. For VX, the files with one are the July through December 2013 contracts (`CFE_N13_VX.csv` through `CFE_Z13_VX.csv`), and reading them takes `skiprows=1` in `pd.read_csv`.

### Cboe Pull Index Data

Cboe publishes the full daily history of each of its indices as a single CSV, linked from the [VIX historical data page](https://www.cboe.com/tradable-products/vix/vix-historical-data/). This function downloads one file per symbol in `symbols`. Each file holds the index's entire history and gains a row every day, so there is nothing to skip: every file is downloaded again on every run. An unknown symbol returns a 403 with an XML error body, which the header check catches.

The files are saved as:

```text
Data/Cboe/Indices/day/VIX_History.csv
Data/Cboe/Indices/day/VIX3M_History.csv
Data/Cboe/Indices/day/VVIX_History.csv
```

With `verbose` on, the function prints the last date in each file, which is a quick check that the data is current. It returns the list of file names it saved.


```python
index_files = cboe_pull_index_data(
    base_directory=DATA_DIR,
    symbols=["VIX", "VIX3M", "VVIX"],
    source="Cboe",
    asset_class="Indices",
    timespan="day",
    pause=0.5,
    verbose=True,
)
```

    Downloaded VIX (VIX_History.csv), last date 12/04/2026.


    Downloaded VIX3M (VIX3M_History.csv), last date 12/04/2026.


    Downloaded VVIX (VVIX_History.csv), last date 12/04/2026.


    Cboe index data complete: 3 downloaded, saved to /home/jared/Cloud_Storage/Dropbox/Websites/Data/Cboe/Indices/day.
    --------------------


The files don't all share a layout. Some indices have full OHLC history, with a `DATE,OPEN,HIGH,LOW,CLOSE` header. Others only have a single value per day, under a `DATE,<SYMBOL>` header. VIX is one of the first type:


```python
indices_directory = Path(DATA_DIR) / "Cboe" / "Indices" / "day"

df_vix = pd.read_csv(indices_directory / "VIX_History.csv")
display(df_vix.tail())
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
      <th>DATE</th>
      <th>OPEN</th>
      <th>HIGH</th>
      <th>LOW</th>
      <th>CLOSE</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>9326</th>
      <td>11/30/2026</td>
      <td>23.26</td>
      <td>24.08</td>
      <td>21.49</td>
      <td>21.96</td>
    </tr>
    <tr>
      <th>9327</th>
      <td>12/01/2026</td>
      <td>21.37</td>
      <td>21.41</td>
      <td>19.10</td>
      <td>19.26</td>
    </tr>
    <tr>
      <th>9328</th>
      <td>12/02/2026</td>
      <td>19.86</td>
      <td>19.93</td>
      <td>18.19</td>
      <td>18.38</td>
    </tr>
    <tr>
      <th>9329</th>
      <td>12/03/2026</td>
      <td>18.61</td>
      <td>21.87</td>
      <td>18.06</td>
      <td>18.46</td>
    </tr>
    <tr>
      <th>9330</th>
      <td>12/04/2026</td>
      <td>21.49</td>
      <td>22.42</td>
      <td>18.98</td>
      <td>21.67</td>
    </tr>
  </tbody>
</table>
</div>


And VVIX is one of the second:


```python
df_vvix = pd.read_csv(indices_directory / "VVIX_History.csv")
display(df_vvix.tail())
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
      <th>DATE</th>
      <th>VVIX</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>5156</th>
      <td>11/30/2026</td>
      <td>100.91</td>
    </tr>
    <tr>
      <th>5157</th>
      <td>12/01/2026</td>
      <td>89.93</td>
    </tr>
    <tr>
      <th>5158</th>
      <td>12/02/2026</td>
      <td>86.95</td>
    </tr>
    <tr>
      <th>5159</th>
      <td>12/03/2026</td>
      <td>88.18</td>
    </tr>
    <tr>
      <th>5160</th>
      <td>12/04/2026</td>
      <td>101.44</td>
    </tr>
  </tbody>
</table>
</div>


### Cboe Process Data

The examples above each pull a single root or a few symbols. `cboe_process_data` is the script that refreshes everything at once. It defines what to pull in a set of module-level settings:

* `GLOBAL_FUTURES_ROOTS` maps each futures root to the duration types to pull for it.
* `GLOBAL_ARCHIVE_ROOTS` lists the roots to pull from the pre-2013 archive.
* `GLOBAL_INDEX_SYMBOLS` lists the indices to pull.
* `GLOBAL_FORCE_DOWNLOAD`, `GLOBAL_PAUSE`, and `GLOBAL_VERBOSE` are passed through to every pull.

Here are their current values:


```python
print(f"GLOBAL_FUTURES_ROOTS: {cboe_process_data.GLOBAL_FUTURES_ROOTS}")
print(f"GLOBAL_ARCHIVE_ROOTS: {cboe_process_data.GLOBAL_ARCHIVE_ROOTS}")
print(f"GLOBAL_INDEX_SYMBOLS: {cboe_process_data.GLOBAL_INDEX_SYMBOLS}")
print(f"GLOBAL_FORCE_DOWNLOAD: {cboe_process_data.GLOBAL_FORCE_DOWNLOAD}")
print(f"GLOBAL_PAUSE: {cboe_process_data.GLOBAL_PAUSE}")
print(f"GLOBAL_VERBOSE: {cboe_process_data.GLOBAL_VERBOSE}")
```

    GLOBAL_FUTURES_ROOTS: {'VX': ('M',), 'VXM': ('M',)}
    GLOBAL_ARCHIVE_ROOTS: ['VX']
    GLOBAL_INDEX_SYMBOLS: ['VIX', 'VIX1D', 'VIX9D', 'VIX3M', 'VIX6M', 'VIX1Y', 'VVIX', 'SKEW', 'VXN', 'VXD', 'RVX', 'GVZ', 'OVX', 'VXTLT', 'VXEEM', 'VXAPL', 'VXAZN']
    GLOBAL_FORCE_DOWNLOAD: False
    GLOBAL_PAUSE: 0.5
    GLOBAL_VERBOSE: True


Each data type gets its own function. `pull_futures` loops over the roots, running the 2013-onward pull for each one in `GLOBAL_FUTURES_ROOTS` and the archive pull for each one in `GLOBAL_ARCHIVE_ROOTS`. `pull_indices` makes a single call for every symbol in `GLOBAL_INDEX_SYMBOLS`. `main` runs them in order:


```python
def pull_futures():
    """Pull contract data for the futures roots, from 2013 onward and from the archive."""

    # Contracts from 2013 onward
    for root, duration_types in GLOBAL_FUTURES_ROOTS.items():
        cboe_pull_futures_data_post_2013(
            base_directory=DATA_DIR,
            root=root,
            source="Cboe",
            asset_class="Futures",
            timespan="day",
            duration_types=duration_types,
            force_download=GLOBAL_FORCE_DOWNLOAD,
            pause=GLOBAL_PAUSE,
            verbose=GLOBAL_VERBOSE,
        )

    # Contracts from the pre-2013 archive
    for root in GLOBAL_ARCHIVE_ROOTS:
        cboe_pull_futures_data_pre_2013(
            base_directory=DATA_DIR,
            root=root,
            source="Cboe",
            asset_class="Futures",
            timespan="day",
            force_download=GLOBAL_FORCE_DOWNLOAD,
            pause=GLOBAL_PAUSE,
            verbose=GLOBAL_VERBOSE,
        )


def pull_indices():
    """Pull the full daily history for the index symbols."""

    cboe_pull_index_data(
        base_directory=DATA_DIR,
        symbols=GLOBAL_INDEX_SYMBOLS,
        source="Cboe",
        asset_class="Indices",
        timespan="day",
        pause=GLOBAL_PAUSE,
        verbose=GLOBAL_VERBOSE,
    )


def main():
    pulls = [
        pull_futures,
        pull_indices,
    ]

    for pull in pulls:
        pull()
```


Adding a root or an index is a matter of editing those lists. Running the module as a script calls `main`, and here it is run from the notebook. Expired contracts already on disk are skipped, so a routine refresh only downloads the open futures contracts and the index files:


```python
cboe_process_data.GLOBAL_VERBOSE = False

cboe_process_data.main()
```

    Found 176 VX contracts with duration types ('M',).


    Cboe data complete for VX: 9 downloaded, 167 skipped, saved to /home/jared/Cloud_Storage/Dropbox/Websites/Data/Cboe/Futures/day.
    --------------------


    Found 81 VXM contracts with duration types ('M',).


    Cboe data complete for VXM: 6 downloaded, 75 skipped, saved to /home/jared/Cloud_Storage/Dropbox/Websites/Data/Cboe/Futures/day.
    --------------------


    Found 112 VX contracts in the pre-2013 archive.
    Cboe archive data complete for VX: 0 downloaded, 112 skipped, saved to /home/jared/Cloud_Storage/Dropbox/Websites/Data/Cboe/Futures/day.
    --------------------


    Cboe index data complete: 17 downloaded, saved to /home/jared/Cloud_Storage/Dropbox/Websites/Data/Cboe/Indices/day.
    --------------------


## References

1. [Cboe](https://www.cboe.com)
2. [Cboe Futures Exchange Historical Data](https://www.cboe.com/us/futures/market_statistics/historical_data/)
3. [Cboe Futures Exchange Settlement Archive](https://www.cboe.com/markets/us/futures/market-statistics/historical-data/settlement-archive)
4. [Cboe VIX Historical Data](https://www.cboe.com/tradable-products/vix/vix-historical-data/)
5. [Data Pipelining With Coinbase](/posts/data-pipelining-with-coinbase/)
6. [Data Pipelining With Polygon](/posts/data-pipelining-with-polygon/)
7. [Reusable & Extensible Python Functions For Financial Data Analysis](/posts/reusable-extensible-python-functions-financial-data-analysis/)

## Code

{{< post-files >}}
