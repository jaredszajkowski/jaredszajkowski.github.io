import itertools
from pathlib import Path
from typing import Iterator

import pandas as pd
from IPython.display import Markdown, display

from backtest_target_weight_portfolio import backtest_target_weight_portfolio
from create_ma_trend_signals import create_ma_trend_signals
from load_data import load_data
from plot_time_series import plot_time_series
from summary_stats import summary_stats
from yf_pull_data import yf_pull_data


class TrendFollowingStrategy:
    """
    Multi-asset moving average trend following strategy, from data to charts.

    Wraps the full pipeline used by the multi-asset trend following posts: pull
    and combine daily prices, build a month end frame, find the first date the
    slowest moving average is warmed up, generate trend signals on month end
    closes, carry them onto the daily calendar, backtest, build buy and hold
    benchmarks, and compute summary statistics. Every model parameter is passed
    to the constructor, so a portfolio is fully described by the arguments that
    created it.

    Parameters:
    -----------
    fund_list : list[str]
        Tickers to trade, e.g. ``["IVV", "EFA", "EEM"]``. Sorted on construction,
        with ``fund_weights`` reordered to match.
    fund_weights : list[float] | None, optional
        Relative allocation ceiling per fund, in the same order as ``fund_list``.
        Defaults to None, which weights every fund equally.
    ma_type : str, optional
        ``"SMA"`` or ``"EMA"``. Defaults to ``"SMA"``.
    ma_list : list[int] | None, optional
        Moving average spans in months, computed on month end closes. Defaults to
        3 through 12.
    cash_rate : float | pd.Series, optional
        Annualized yield on uninvested cash, as a decimal or a date indexed
        series. Passed to the backtest as ``cash_yield``. Defaults to 0.0.
    starting_cash : float, optional
        Initial portfolio value. Defaults to 10,000.
    cash_contrib : float, optional
        Cash added at each contribution interval. Defaults to 0.
    rebal_interval : int | str, optional
        Rebalance interval in trading days, or ``"ME"`` for month end. Defaults
        to ``"ME"``.
    trans_cost_pct : float, optional
        Transaction cost as a fraction of traded value. Defaults to 0.001.
    leverage : float, optional
        Portfolio level multiplier on every target weight. Defaults to 1.0.
    borrow_spread : float, optional
        Spread over the cash rate charged on borrowed money. Defaults to 0.015.
    label : str | None, optional
        Display name used in table and chart titles. Defaults to ``plan_name``.
    data_dir : Path | str | None, optional
        Base data directory. Defaults to ``config("DATA_DIR")``.
    pull_data : bool, optional
        If True, download fresh prices from Yahoo Finance before loading. If
        False, load the cached pickles only. Defaults to True.
    export : bool, optional
        If True, ``run()`` exports the backtest to Excel and Pickle and
        ``report_plots()`` saves each chart as a PNG, all into the current
        working directory. Defaults to True.

    Examples:
    ---------
    >>> strategy = TrendFollowingStrategy(
    ...     fund_list=["IVV", "EFA", "EEM"], cash_rate=cash_rate, label="All Stock"
    ... ).run()
    >>> strategy.report_stats(table_number)
    >>> strategy.report_plots(figure_number)
    >>> strategy.sweep({"leverage": [1.0, 1.5, 2.0]})
    """

    PRICE_COLUMN = "Adj_Close"

    STATS_COLUMNS = [
        "Data Start Date",
        "Data End Date",
        "Annual Mean Return (Arithmetic)",
        "Annualized Volatility",
        "Annualized Sharpe Ratio",
        "CAGR (Geometric)",
        "Max Drawdown",
        "MAR Ratio",
    ]

    SIGNAL_PARAMS = ("ma_list", "ma_type")
    BACKTEST_PARAMS = ("leverage", "rebal_interval", "trans_cost_pct", "borrow_spread")

    # Column names used for swept parameters in sweep() output
    PARAM_LABELS = {
        "ma_list": "MA List",
        "ma_type": "MA Type",
        "leverage": "Leverage",
        "rebal_interval": "Rebalance Interval",
        "trans_cost_pct": "Transaction Cost",
        "borrow_spread": "Borrow Spread",
    }

    def __init__(
        self,
        fund_list: list[str],
        fund_weights: list[float] | None = None,
        ma_type: str = "SMA",
        ma_list: list[int] | None = None,
        cash_rate: float | pd.Series = 0.0,
        starting_cash: float = 10000,
        cash_contrib: float = 0,
        rebal_interval: int | str = "ME",
        trans_cost_pct: float = 0.001,
        leverage: float = 1.0,
        borrow_spread: float = 0.015,
        label: str | None = None,
        data_dir: Path | str | None = None,
        pull_data: bool = True,
        export: bool = True,
    ):
        if not fund_list:
            raise ValueError("❌ fund_list must contain at least one fund.")

        if len(set(fund_list)) != len(fund_list):
            raise ValueError(f"❌ fund_list contains duplicates: {fund_list}")

        if fund_weights is None:
            fund_weights = [1.0] * len(fund_list)
        elif len(fund_weights) != len(fund_list):
            raise ValueError(
                f"❌ fund_weights must have one entry per fund, got "
                f"{len(fund_weights)} weights for {len(fund_list)} funds."
            )

        ma_type = ma_type.strip().upper()
        if ma_type not in ("EMA", "SMA"):
            raise ValueError(f"❌ ma_type must be 'EMA' or 'SMA', got {ma_type}.")

        ma_list = list(range(3, 13)) if ma_list is None else list(ma_list)
        if not ma_list:
            raise ValueError(
                "❌ ma_list must contain at least one moving average span."
            )

        # Sort the funds, carrying each weight along with its fund
        pairs = sorted(zip(fund_list, fund_weights))
        self.fund_list = [fund for fund, _ in pairs]
        self.fund_weights = [float(weight) for _, weight in pairs]

        self.ma_type = ma_type
        self.ma_list = ma_list
        self.cash_rate = cash_rate
        self.starting_cash = starting_cash
        self.cash_contrib = cash_contrib
        self.rebal_interval = rebal_interval
        self.trans_cost_pct = trans_cost_pct
        self.leverage = leverage
        self.borrow_spread = borrow_spread
        self.label = label if label is not None else self.plan_name
        self.pull_data = pull_data
        self.export = export

        if data_dir is None:
            from settings import config

            data_dir = config("DATA_DIR")
        self.data_dir = data_dir

        # Populated by load_data() and run()
        self._fund_data = None
        self._results = None

    def __repr__(self) -> str:
        status = "run" if self._results is not None else "not run"
        return (
            f"TrendFollowingStrategy({self.label!r}, funds={self.fund_list}, "
            f"{self.ma_type} {self.ma_list}, leverage={self.leverage}, {status})"
        )

    @property
    def plan_name(self) -> str:
        """Prefix for every exported file, so portfolios never overwrite each other."""
        return "_".join(self.fund_list)

    # ------------------------------------------------------------------
    # Pipeline
    # ------------------------------------------------------------------

    def load_data(self) -> pd.DataFrame:
        """
        Pull (optionally) and combine daily prices, then build the month end frame.

        Sets ``fund_data``, ``month_end_data``, ``inception``, and
        ``warmup_index``. Returns ``fund_data``.
        """
        if self.pull_data:
            for fund in self.fund_list:
                yf_pull_data(
                    base_directory=self.data_dir,
                    ticker=fund,
                    adjusted=False,
                    source="Yahoo_Finance",
                    asset_class="Exchange_Traded_Funds",
                    excel_export=True,
                    pickle_export=True,
                    output_confirmation=False,
                )

        # Combine into a single date indexed frame, with columns carrying the ticker
        frames = []
        for fund in self.fund_list:
            data = load_data(
                base_directory=self.data_dir,
                ticker=fund,
                source="Yahoo_Finance",
                asset_class="Exchange_Traded_Funds",
                timeframe="day",
                file_format="pickle",
            )
            data = data.rename(
                columns={
                    "Adj Close": f"{fund}_Adj_Close",
                    "Close": f"{fund}_Close",
                }
            )
            frames.append(data[[f"{fund}_Adj_Close", f"{fund}_Close"]])

        fund_data = pd.concat(frames, axis=1).sort_index()

        # The moving averages are defined in calendar months, so build a second
        # frame holding one row per month, stamped at the last trading day
        # actually present in the data rather than at the calendar month end.
        # Keeping the real trading date means each month's signal lands on the
        # row the "ME" rebalance fires on.
        month_end_data = fund_data.groupby(fund_data.index.to_period("M")).tail(1)

        # Drop the trailing month if it is still in progress, so the newest
        # average is not computed from a partial month
        last_date = fund_data.index[-1]
        if last_date < last_date + pd.offsets.BMonthEnd(0):
            month_end_data = month_end_data.iloc[:-1]

        # Inception dates. The last fund to launch caps the usable history
        first_valid = {
            fund: fund_data[f"{fund}_Adj_Close"].first_valid_index()
            for fund in self.fund_list
        }
        inception = pd.DataFrame(
            {
                "Inception": [first_valid[fund] for fund in self.fund_list],
                "Observations": [
                    fund_data[f"{fund}_Adj_Close"].count() for fund in self.fund_list
                ],
            },
            index=self.fund_list,
        )
        last_inception = max(first_valid.values())

        self._fund_data = fund_data
        self.month_end_data = month_end_data
        self.inception = inception
        self.warmup_index = month_end_data.index[month_end_data.index >= last_inception]

        return fund_data

    @property
    def fund_data(self) -> pd.DataFrame:
        if self._fund_data is None:
            self.load_data()
        return self._fund_data

    def start_date_for(self, ma_list: list[int] | None = None) -> str:
        """
        First tradeable date for a moving average grid.

        Allows the longest average one full span of months to warm up past the
        last fund's inception, measured on the month end calendar the averages
        are built on.
        """
        ma_list = self.ma_list if ma_list is None else ma_list
        self.fund_data  # ensure data is loaded
        span = max(ma_list)
        if span >= len(self.warmup_index):
            raise ValueError(
                f"❌ Not enough history to warm up a {span} month average: only "
                f"{len(self.warmup_index)} month ends since the last inception."
            )
        return self.warmup_index[span].strftime("%Y-%m-%d")

    def generate_signals(
        self,
        ma_list: list[int] | None = None,
        ma_type: str | None = None,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Generate month end signals and carry them forward onto the daily calendar.

        Signals are computed across the full price history so the averages
        entering the first row of the backtest are already warmed up. The book
        is marked daily while the signal only updates monthly, which keeps
        drawdown and volatility measured at daily resolution.

        Returns
        -------
        tuple[pd.DataFrame, pd.DataFrame]
            ``(signals, signals_daily)``: the month end frame and its daily
            forward filled counterpart.
        """
        fund_data = self.fund_data  # loads data on first use

        signals = create_ma_trend_signals(
            fund_list=self.fund_list,
            price_df=self.month_end_data,
            ma_list=self.ma_list if ma_list is None else ma_list,
            ma_type=self.ma_type if ma_type is None else ma_type,
            price_column=self.PRICE_COLUMN,
            signal_lag=0,
            output_confirmation=False,
            fund_weights=self.fund_weights,
        )

        signals_daily = signals.reindex(fund_data.index, method="ffill")
        return signals, signals_daily

    def backtest(
        self,
        signals_daily: pd.DataFrame | None = None,
        start_date: str | None = None,
        export: bool = False,
        **overrides,
    ) -> pd.DataFrame:
        """
        Backtest a set of daily target weights.

        Any of ``leverage``, ``rebal_interval``, ``trans_cost_pct``,
        ``borrow_spread``, ``starting_cash``, ``cash_contrib``, or ``cash_rate``
        can be overridden for this call without changing the instance.
        ``signals_daily`` and ``start_date`` default to the ones from ``run()``.
        """
        allowed = set(self.BACKTEST_PARAMS) | {
            "starting_cash",
            "cash_contrib",
            "cash_rate",
        }
        unknown = set(overrides) - allowed
        if unknown:
            raise TypeError(f"❌ Unknown backtest overrides: {sorted(unknown)}")

        params = {name: getattr(self, name) for name in allowed}
        params.update(overrides)

        if signals_daily is None:
            signals_daily = self._require("signals_daily")
        if start_date is None:
            start_date = self._require("start_date")

        return backtest_target_weight_portfolio(
            fund_list=self.fund_list,
            price_df=self.fund_data,
            weights_df=signals_daily,
            price_column=self.PRICE_COLUMN,
            starting_cash=params["starting_cash"],
            cash_contrib=params["cash_contrib"],
            cash_yield=params["cash_rate"],
            borrow_spread=params["borrow_spread"],
            leverage=params["leverage"],
            rebal_interval=params["rebal_interval"],
            trans_cost_pct=params["trans_cost_pct"],
            start_date=start_date,
            excel_export=export,
            pickle_export=export,
            output_confirmation=False,
        )

    def run(self) -> "TrendFollowingStrategy":
        """
        Run the full pipeline and store the results as attributes.

        Sets ``fund_data``, ``month_end_data``, ``inception``, ``start_date``,
        ``signals``, ``signals_daily``, ``signal_strength``, ``strat``,
        ``comparison``, ``sum_stats``, ``exposure``, ``total_exposure``, and
        ``drawdown``.
        Returns ``self`` so construction and running can be chained.
        """
        # Reuse data already loaded by an explicit load_data() call rather than
        # pulling it a second time
        if self._fund_data is None:
            self.load_data()
        start_date = self.start_date_for()
        signals, signals_daily = self.generate_signals()

        # Store these first so backtest() can default to them
        self._results = {
            "start_date": start_date,
            "signals": signals,
            "signals_daily": signals_daily,
        }

        strat = self.backtest(export=self.export)

        # Buy and hold benchmarks: each fund on its own, plus an equal weighted
        # basket bought once on day one and left alone
        comparison = pd.DataFrame(index=strat.index)
        comparison["Trend Model"] = strat["Total_Value"]

        equal_weight = pd.DataFrame(index=strat.index)
        for fund in self.fund_list:
            prices = self.fund_data.loc[strat.index, f"{fund}_Adj_Close"]
            # Operation order matches the posts exactly; regrouping changes the
            # float rounding enough to move tied drawdown trough dates
            comparison[f"{fund} Buy & Hold"] = (
                self.starting_cash * prices / prices.iloc[0]
            )
            equal_weight[fund] = (
                (self.starting_cash / len(self.fund_list)) * prices / prices.iloc[0]
            )
        comparison["Equal Weight Buy & Hold"] = equal_weight.sum(axis=1)

        # Summary statistics, one row per series
        returns_comparison = comparison.pct_change().dropna()
        sum_stats = pd.concat(
            [
                summary_stats(
                    fund_list=[col],
                    df=returns_comparison[[col]],
                    period="Daily",
                    use_calendar_days=False,
                    excel_export=False,
                    pickle_export=False,
                    output_confirmation=False,
                )
                for col in returns_comparison.columns
            ]
        )

        # Signal strength, exposure, and drawdown, extracted for plotting
        signal_strength = signals[
            [f"{fund}_Signal_Strength" for fund in self.fund_list]
        ].copy()
        signal_strength.columns = self.fund_list

        exposure = pd.DataFrame(index=strat.index)
        for fund in self.fund_list:
            exposure[fund] = strat[f"{fund}_AA_%_Invested"]
        exposure["Cash"] = strat["Cash_%"]

        # Combined weight across all funds, plus the cash weight
        total_exposure = pd.DataFrame(
            {
                "Total Funds": strat["Total_AA_%_Invested"],
                "Cash": strat["Cash_%"],
            }
        )

        self._results.update(
            {
                "signal_strength": signal_strength[start_date:],
                "strat": strat,
                "comparison": comparison,
                "sum_stats": sum_stats,
                "exposure": exposure,
                "total_exposure": total_exposure,
                "drawdown": comparison / comparison.cummax() - 1,
            }
        )

        return self

    def _require(self, name: str):
        if self._results is None or name not in self._results:
            raise RuntimeError(
                f"❌ {name} is not available until {self.label!r} has been run; "
                f"call .run() first."
            )
        return self._results[name]

    def __getattr__(self, name: str):
        # Only reached when normal lookup fails, so expose run() results as
        # attributes (strategy.strat, strategy.sum_stats, ...)
        if name.startswith("_"):
            raise AttributeError(name)
        results = self.__dict__.get("_results")
        if results is not None and name in results:
            return results[name]
        if name in self._RESULT_NAMES:
            return self._require(name)
        raise AttributeError(
            f"{type(self).__name__!r} object has no attribute {name!r}"
        )

    _RESULT_NAMES = (
        "start_date",
        "signals",
        "signals_daily",
        "signal_strength",
        "strat",
        "comparison",
        "sum_stats",
        "exposure",
        "total_exposure",
        "drawdown",
    )

    def to_dict(self) -> dict:
        """Results in the dict shape returned by part 2's ``run_portfolio``."""
        return {
            "fund_list": self.fund_list,
            "plan_name": self.plan_name,
            "fund_data": self.fund_data,
            "inception": self.inception,
            **{name: self._require(name) for name in self._RESULT_NAMES},
        }

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    @staticmethod
    def _numbered(kind: str, counter: Iterator[int] | None, text: str) -> str:
        return f"{kind} {next(counter)}: {text}" if counter is not None else text

    def report_stats(self, table_number: Iterator[int] | None = None) -> None:
        """
        Display the inception table, the traded date range, and summary statistics.

        ``table_number`` is the post wide ``itertools.count`` used to number
        tables; if omitted the captions are unnumbered.
        """
        strat = self._require("strat")

        display(
            Markdown(
                self._numbered(
                    "Table",
                    table_number,
                    f"{self.label}, Fund Inception Dates And Observation Counts",
                )
            )
        )
        display(self.inception)

        print(f"Backtest start date: {self.start_date}")
        print(f"Backtest end date:   {strat.index[-1].date()}")
        print(
            f"Trading days: {strat.shape[0]}, "
            f"rebalances: {(strat['Rebalance'] == 'Yes').sum()}"
        )
        print(
            f"Total transaction costs: "
            f"${strat['Cum_Total_Transaction_Costs'].iloc[-1]:,.2f}"
        )
        print(
            f"Total cash interest earned: ${strat['Cum_Cash_Interest'].iloc[-1]:,.2f}"
        )
        print(f"Final portfolio value: ${strat['Total_Value'].iloc[-1]:,.2f}")

        display(
            Markdown(
                self._numbered(
                    "Table",
                    table_number,
                    f"{self.label}, Trend Model vs Buy & Hold Summary Statistics",
                )
            )
        )
        display(self.sum_stats[self.STATS_COLUMNS])

    def report_plots(
        self,
        figure_number: Iterator[int] | None = None,
    ) -> None:
        """
        Draw the signal strength, portfolio value, drawdown, exposure by fund, and
        total exposure charts.

        ``figure_number`` is the post wide ``itertools.count`` used to number
        figures; if omitted the titles are unnumbered.
        """
        self._require("strat")
        caption = "Data Source: Yahoo Finance, Analysis by the Author"
        common = dict(
            plot_start_date=None,
            plot_end_date=None,
            plot_columns="All",
            x_label="Date",
            x_format="Year",
            x_tick_spacing=2,
            x_tick_start=None,
            x_tick_rotation=0,
            y_tick_rotation=0,
            caption=caption,
        )

        def title(text: str) -> str:
            return self._numbered("Figure", figure_number, f"{self.label}, {text}")

        plot_time_series(
            df=self.signal_strength,
            title=title("Signal Strength By Fund"),
            y_label="Signal Strength",
            y_format="Decimal",
            y_format_decimal_places=2,
            y_tick_spacing=0.1,
            y_min=0,
            y_max=1,
            **common,
        )

        plot_time_series(
            df=self.comparison,
            title=title(
                f"Portfolio Value, Trend Model vs Buy & Hold, "
                f"${self.starting_cash:,.0f} Initial Allocation"
            ),
            y_label="Portfolio Value ($)",
            y_format="Decimal",
            y_format_decimal_places=0,
            y_tick_spacing="Auto",
            y_min=0,
            emphasis_columns="Trend Model",
            **common,
        )

        plot_time_series(
            df=self.drawdown,
            title=title("Drawdown, Trend Model vs Buy & Hold"),
            y_label="Drawdown",
            y_format="Percentage",
            y_format_decimal_places=0,
            y_tick_spacing=0.1,
            emphasis_columns="Trend Model",
            y_max=0,
            **common,
        )

        plot_time_series(
            df=self.exposure,
            title=title("Portfolio Exposure By Fund"),
            y_label="Weight",
            y_format="Percentage",
            y_format_decimal_places=0,
            y_tick_spacing="Auto",
            **common,
        )

        plot_time_series(
            df=self.total_exposure,
            title=title("Portfolio Exposure, Total Fund Value vs Cash"),
            y_label="Weight",
            y_format="Percentage",
            y_format_decimal_places=0,
            y_tick_spacing="Auto",
            **common,
        )

    # ------------------------------------------------------------------
    # Sensitivity
    # ------------------------------------------------------------------

    def sweep(
        self,
        param_grid: dict[str, list],
        start_date: str | None = None,
    ) -> pd.DataFrame:
        """
        Re-run the backtest over every combination of the parameters given.

        Signal parameters (``ma_list``, ``ma_type``) regenerate the signals;
        backtest parameters (``leverage``, ``rebal_interval``,
        ``trans_cost_pct``, ``borrow_spread``) reuse them. Nothing is exported
        and the instance is left unchanged.

        Parameters
        ----------
        param_grid : dict[str, list]
            Parameter name to list of values, e.g.
            ``{"rebal_interval": [21, "ME"], "trans_cost_pct": [0.0, 0.001]}``.
        start_date : str | None, optional
            ``None`` uses each row's own warm-up start (the run's start date when
            ``ma_list`` is not swept). ``"common"`` holds every row to the
            warm-up of the slowest ``ma_list`` in the grid, so rows share an
            identical sample. Any other string is used as the start date.

        Returns
        -------
        pd.DataFrame
            One row per combination: the swept parameters under their display
            names in ``PARAM_LABELS`` (e.g. ``"Leverage"``), then CAGR,
            Volatility, Sharpe, Max Drawdown, MAR Ratio, Mean Gross Exposure,
            Mean Cash Allocation, Days Borrowing, Interest Earned, Interest
            Paid, Total Costs, and Final Value.
        """
        if not param_grid:
            raise ValueError("❌ param_grid must contain at least one parameter.")

        unknown = set(param_grid) - set(self.SIGNAL_PARAMS) - set(self.BACKTEST_PARAMS)
        if unknown:
            raise ValueError(
                f"❌ Cannot sweep {sorted(unknown)}; choose from "
                f"{list(self.SIGNAL_PARAMS) + list(self.BACKTEST_PARAMS)}."
            )

        self.fund_data  # ensure data is loaded

        if start_date == "common":
            grids = param_grid.get("ma_list", [self.ma_list])
            start_date = self.start_date_for(max(grids, key=max))

        names = list(param_grid)
        signal_cache = {}
        rows = []

        for values in itertools.product(*(param_grid[name] for name in names)):
            combo = dict(zip(names, values))
            ma_list = combo.get("ma_list", self.ma_list)
            ma_type = combo.get("ma_type", self.ma_type)

            key = (tuple(ma_list), ma_type)
            if key not in signal_cache:
                if (
                    key == (tuple(self.ma_list), self.ma_type)
                    and self._results is not None
                ):
                    signal_cache[key] = self.signals_daily
                else:
                    signal_cache[key] = self.generate_signals(ma_list, ma_type)[1]

            run = self.backtest(
                signals_daily=signal_cache[key],
                start_date=start_date or self.start_date_for(ma_list),
                export=False,
                **{k: v for k, v in combo.items() if k in self.BACKTEST_PARAMS},
            )

            run_stats = summary_stats(
                fund_list=["Run"],
                df=run[["Return"]].dropna(),
                period="Daily",
                use_calendar_days=False,
                excel_export=False,
                pickle_export=False,
                output_confirmation=False,
            ).iloc[0]

            interest = run["Cash_Interest"]

            rows.append(
                {
                    **{self.PARAM_LABELS[k]: v for k, v in combo.items()},
                    "CAGR": run_stats["CAGR (Geometric)"],
                    "Volatility": run_stats["Annualized Volatility"],
                    "Sharpe": run_stats["Annualized Sharpe Ratio"],
                    "Max Drawdown": run_stats["Max Drawdown"],
                    "MAR Ratio": run_stats["MAR Ratio"],
                    "Mean Gross Exposure": run["Total_AA_%_Invested"].mean(),
                    "Mean Cash Allocation": run["Cash_%"].mean(),
                    "Days Borrowing": run["Borrowing"].mean(),
                    "Interest Earned": interest[interest > 0].sum(),
                    "Interest Paid": interest[interest < 0].sum(),
                    "Total Costs": run["Cum_Total_Transaction_Costs"].iloc[-1],
                    "Final Value": run["Total_Value"].iloc[-1],
                }
            )

        return pd.DataFrame(rows)
