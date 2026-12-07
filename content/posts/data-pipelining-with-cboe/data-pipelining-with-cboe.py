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
# This post is the third in the series of data pipelining. The first, [Coinbase](/posts/data-pipelining-with-coinbase/), and second, [Polygon](/posts/data-pipelining-with-polygon/), covered crypto assets and equities, etfs, indices, futures, and options respectively. This one covers volatility, specifically the data available from [Cboe](https://www.cboe.com), and includes daily history for VIX futures contracts and for several volatility indices.
#
# Pulling data from Cboe is simpler than either Coinbase or Polygon. There is no API key and no rate limit tier, and the data comes as plain CSV files rather than JSON responses that have to be parsed and reassembled into dataframes. Cboe does reject requests that don't carry a browser-like `User-Agent` header, returning a 403 or 404 page, so every request sends a header.
#
# The files are saved exactly as Cboe provides them, but there are two checks that are performed before they are saved:
#
# * Each response must start with the expected CSV header, so an error page is never saved as data.
# * Each file is written to a temporary `.tmp` file and then moved into place with `os.replace`, so a failed write never leaves a partial file on disk.
#
# Any failure raises an exception immediately rather than logging and moving on. Files already saved are kept, so re-running after a failure picks up where the failed run stopped.
#
# Following the same convention as the Polygon functions, `cboe_pull_futures_data` handles futures contracts, with pre-2013 and post-2013 handled separately, and `cboe_pull_index_data` handles the indices. `cboe_process_data` incorporates both together to allow for simple updating of the entire dataset.

# %% [markdown]
# ## Python Imports

# %%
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

# %% [markdown]
# ## Python Functions

# %% [markdown]
# Here are the modules needed for this project:
#
# * [cboe_pull_futures_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_pull_futures_data): Download the daily history CSV for each contract of a Cboe futures root. The module holds `cboe_pull_futures_data_post_2013` and `cboe_pull_futures_data_pre_2013`, along with the helpers that build their contract lists, `cboe_fetch_futures_contract_list_post_2013` and `cboe_fetch_futures_contract_list_pre_2013`.
# * [cboe_pull_index_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_pull_index_data): Download the full daily history CSV for each Cboe index.
# * [cboe_process_data](/posts/reusable-extensible-python-functions-financial-data-analysis/#cboe_process_data): Run the futures and index pulls for a configured set of futures roots and index symbols.
#
# The post also uses `extract_python_source` to quote the functions in `cboe_process_data` below, so the code shown always matches the current source.

# %%
from cboe_pull_futures_data import (
    cboe_fetch_futures_contract_list_post_2013,
    cboe_fetch_futures_contract_list_pre_2013,
    cboe_pull_futures_data_post_2013,
    cboe_pull_futures_data_pre_2013,
)
from cboe_pull_index_data import cboe_pull_index_data
import cboe_process_data
from extract_python_source import extract_python_source

# %% [markdown]
# ## Function Usage

# %% [markdown]
# All of the functions take the same `base_directory`, `source`, `asset_class`, and `timespan` arguments as the Polygon functions, and assemble them into a directory of the form `{base_directory}/{source}/{asset_class}/{timespan}`. Cboe only publishes daily history through these endpoints, so `timespan` is always `day` here, but it keeps the convention consistent across the different functions.

# %% [markdown]
# ### Cboe Fetch Futures Contract List Post 2013

# %% [markdown]
# The Cboe Futures Exchange (CFE) [historical data page](https://www.cboe.com/us/futures/market_statistics/historical_data/) lists a download link for every contract since 2013. The page builds that list from a JSON endpoint, which this function calls directly. The endpoint groups the contracts by year, so the function flattens them into a single list sorted by expiration date.
#
# The `duration_types` argument filters the list. `("M",)` keeps the standard monthly contracts, `("W",)` keeps the weeklies, and `None` keeps everything. An unknown root doesn't produce an error status from Cboe, just an empty list, so the function raises a `ValueError` when nothing is left after filtering. 
#
# Each contract is a dictionary, so the list drops straight into a DataFrame. Here are the last five monthly VX contracts:

# %%
contracts_post_2013 = cboe_fetch_futures_contract_list_post_2013(
    root="VX",
    duration_types=("M",),
)

display(pd.DataFrame(contracts_post_2013).tail())

# %% [markdown]
# The `path` field is relative to the Cboe endpoint, and is what the next function downloads.

# %% [markdown]
# ### Cboe Pull Futures Data Post 2013

# %% [markdown]
# This function calls the one above and downloads each contract's CSV. Once a contract has expired, its history no longer changes, so an expired contract that already has a file on disk is skipped. Open contracts, including one that expires today, are downloaded again on every run, since each trading day adds a row. Setting `force_download` downloads everything again, expired or not.
#
# The function returns a dictionary listing the downloaded and skipped file names. Here it is for the mini VIX futures (VXM), with the files saved as:
#
# ```text
# Data/Cboe/Futures/day/VXM_2027-02-17.csv
# Data/Cboe/Futures/day/VXM_2027-03-17.csv
# ...
# ```
#
# Each file is named for the contract's expiration date, so files from different roots sit side by side in the same directory.

# %%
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

# %% [markdown]
# Here are the last five rows of the front month contract:

# %%
futures_directory = Path(DATA_DIR) / "Cboe" / "Futures" / "day"

front_month = summary_post_2013["downloaded"][0]
print(front_month)

df_vxm = pd.read_csv(futures_directory / front_month)
display(df_vxm.tail())

# %% [markdown]
# ### Cboe Fetch Futures Contract List Pre 2013

# %% [markdown]
# Contracts from 2004 through 2013 aren't in the JSON endpoint. They're in a separate [settlement archive](https://www.cboe.com/markets/us/futures/market-statistics/historical-data/settlement-archive), and getting the list out of it takes a little more effort. The archive page builds its download links in the browser from a contract list embedded in one of its JavaScript files, so the page HTML on its own only shows the 2013 contracts. The function reads the page, finds the JavaScript files it loads, and searches each one for the contract list.
#
# Those JavaScript file names are content hashes that change whenever Cboe redeploys the site, so the search runs on every call rather than using a saved file name. If no file holds the list, the function raises and says the page layout may have changed.
#
# The archive covers several roots besides VX (for example `VM`, `GV`, `OV`, and `VXEM`), and the function keeps only the one asked for. If that root isn't in the archive, the error message lists the roots that are.
#
# Lastly, the contracts are sorted by the month code and year in the file name (`CFE_F05_VX.csv` is January 2005) rather than by the archive's own `contract_dt` field, which is wrong for some contracts. Here are the first five VX contracts:

# %%
contracts_pre_2013 = cboe_fetch_futures_contract_list_pre_2013(root="VX")

display(pd.DataFrame(contracts_pre_2013).head())

# %% [markdown]
# ### Cboe Pull Futures Data Pre 2013

# %% [markdown]
# This one works like its 2013-onward counterpart. Every archive contract has long since expired, so any contract already on disk is skipped unless `force_download` is set. The files land in the same directory as the newer contracts, under the archive's own names:
#
# ```text
# Data/Cboe/Futures/day/CFE_F05_VX.csv
# Data/Cboe/Futures/day/CFE_G05_VX.csv
# ...
# ```
#
# The header check is a little looser here, since some archive files open with a one-line disclaimer before the header. The header is accepted on either of the first two lines.

# %%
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

# %% [markdown]
# Here are the first five rows of the January 2005 contract:

# %%
df_vx_2005 = pd.read_csv(futures_directory / "CFE_F05_VX.csv")
display(df_vx_2005.head())

# %% [markdown]
# Note that the CSVs are saved raw, so any disclaimer line stays in the file. For VX, the files with one are the July through December 2013 contracts (`CFE_N13_VX.csv` through `CFE_Z13_VX.csv`), and reading them takes `skiprows=1` in `pd.read_csv`.

# %% [markdown]
# ### Cboe Pull Index Data

# %% [markdown]
# Cboe publishes the full daily history of each of its indices as a single CSV, linked from the [VIX historical data page](https://www.cboe.com/tradable-products/vix/vix-historical-data/). This function downloads one file per symbol in `symbols`. Each file holds the index's entire history and gains a row every day, so there is nothing to skip: every file is downloaded again on every run. An unknown symbol returns a 403 with an XML error body, which the header check catches.
#
# The files are saved as:
#
# ```text
# Data/Cboe/Indices/day/VIX_History.csv
# Data/Cboe/Indices/day/VIX3M_History.csv
# Data/Cboe/Indices/day/VVIX_History.csv
# ```
#
# With `verbose` on, the function prints the last date in each file, which is a quick check that the data is current. It returns the list of file names it saved.

# %%
index_files = cboe_pull_index_data(
    base_directory=DATA_DIR,
    symbols=["VIX", "VIX3M", "VVIX"],
    source="Cboe",
    asset_class="Indices",
    timespan="day",
    pause=0.5,
    verbose=True,
)

# %% [markdown]
# The files don't all share a layout. Some indices have full OHLC history, with a `DATE,OPEN,HIGH,LOW,CLOSE` header. Others only have a single value per day, under a `DATE,<SYMBOL>` header. VIX is one of the first type:

# %%
indices_directory = Path(DATA_DIR) / "Cboe" / "Indices" / "day"

df_vix = pd.read_csv(indices_directory / "VIX_History.csv")
display(df_vix.tail())

# %% [markdown]
# And VVIX is one of the second:

# %%
df_vvix = pd.read_csv(indices_directory / "VVIX_History.csv")
display(df_vvix.tail())

# %% [markdown]
# ### Cboe Process Data

# %% [markdown]
# The examples above each pull a single root or a few symbols. `cboe_process_data` is the script that refreshes everything at once. It defines what to pull in a set of module-level settings:
#
# * `GLOBAL_FUTURES_ROOTS` maps each futures root to the duration types to pull for it.
# * `GLOBAL_ARCHIVE_ROOTS` lists the roots to pull from the pre-2013 archive.
# * `GLOBAL_INDEX_SYMBOLS` lists the indices to pull.
# * `GLOBAL_FORCE_DOWNLOAD`, `GLOBAL_PAUSE`, and `GLOBAL_VERBOSE` are passed through to every pull.
#
# Here are their current values:

# %%
print(f"GLOBAL_FUTURES_ROOTS: {cboe_process_data.GLOBAL_FUTURES_ROOTS}")
print(f"GLOBAL_ARCHIVE_ROOTS: {cboe_process_data.GLOBAL_ARCHIVE_ROOTS}")
print(f"GLOBAL_INDEX_SYMBOLS: {cboe_process_data.GLOBAL_INDEX_SYMBOLS}")
print(f"GLOBAL_FORCE_DOWNLOAD: {cboe_process_data.GLOBAL_FORCE_DOWNLOAD}")
print(f"GLOBAL_PAUSE: {cboe_process_data.GLOBAL_PAUSE}")
print(f"GLOBAL_VERBOSE: {cboe_process_data.GLOBAL_VERBOSE}")

# %% [markdown]
# Each data type gets its own function. `pull_futures` loops over the roots, running the 2013-onward pull for each one in `GLOBAL_FUTURES_ROOTS` and the archive pull for each one in `GLOBAL_ARCHIVE_ROOTS`. `pull_indices` makes a single call for every symbol in `GLOBAL_INDEX_SYMBOLS`. `main` runs them in order:

# %% tags=["remove_input"]
process_data_source = Path(SOURCE_DIR) / "cboe_process_data.py"

display(
    Markdown(
        "```python\n"
        + "\n\n\n".join(
            extract_python_source(process_data_source, name=name)
            for name in ["pull_futures", "pull_indices", "main"]
        )
        + "\n```"
    )
)

# %% [markdown]
# Adding a root or an index is a matter of editing those lists. Running the module as a script calls `main`, and here it is run from the notebook. Expired contracts already on disk are skipped, so a routine refresh only downloads the open futures contracts and the index files:

# %%
cboe_process_data.GLOBAL_VERBOSE = False

cboe_process_data.main()

# %% [markdown]
# ## References

# %% [markdown]
# 1. [Cboe](https://www.cboe.com)
# 2. [Cboe Futures Exchange Historical Data](https://www.cboe.com/us/futures/market_statistics/historical_data/)
# 3. [Cboe Futures Exchange Settlement Archive](https://www.cboe.com/markets/us/futures/market-statistics/historical-data/settlement-archive)
# 4. [Cboe VIX Historical Data](https://www.cboe.com/tradable-products/vix/vix-historical-data/)
# 5. [Data Pipelining With Coinbase](/posts/data-pipelining-with-coinbase/)
# 6. [Data Pipelining With Polygon](/posts/data-pipelining-with-polygon/)
# 7. [Reusable & Extensible Python Functions For Financial Data Analysis](/posts/reusable-extensible-python-functions-financial-data-analysis/)
