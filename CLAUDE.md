# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Personal quantitative finance blog at https://www.jaredszajkowski.com, built with Hugo (Congo theme) and automated with PyDoit. Blog posts are authored as Jupyter notebooks, executed, exported to Markdown, then assembled into Hugo content.

## Key Commands

### Hugo (site)
```bash
hugo server          # Local dev server
hugo                 # Build site to public/
```

### PyDoit (full build pipeline)
```bash
uv run doit                 # Run all tasks in dependency order
uv run doit <task_name>     # Run a specific task (e.g., uv run doit run_post_notebooks)
```

**Task execution order** (each depends on the prior):
1. `config` — create required directories
2. `list_posts_subdirs` — enumerate post directories
3. `run_post_notebooks` — execute changed notebooks (hash-based change detection)
4. `export_post_notebooks` — convert to HTML, PDF, and Markdown
5. `build_post_indices` — combine `frontmatter.md` + notebook `.md` → `index.md`
6. `copy_notebook_exports` — copy `.html` exports into `static/posts/<slug>/`
7. `copy_projects_research_exports` — copy research HTML into `static/projects-research/`
8. `create_schwab_callback` — write OAuth callback page
9. `clean_public` — remove `public/`
10. `build_site` — run `hugo`

Everything that writes into `static/` (6–8) runs *before* `hugo`, since the build copies `static/` into `public/`. Keep it that way when adding tasks.

### Python environment (uv)
```bash
uv sync                      # Create/update .venv from pyproject.toml + uv.lock
uv run doit                  # Run the pipeline inside the project env
uv add <pkg>                 # Add a runtime dependency (updates pyproject.toml + uv.lock)
uv add --group dev <pkg>     # Add a dev-only dependency
```

Dependencies live in `pyproject.toml`, pinned by `uv.lock`; the env is the uv-managed `.venv/` at the repo root (Python 3.14, `requires-python = ">=3.13"`). `uv sync` installs the `dev` group (`black[jupyter]`, `jupytext`) by default.

`uv.lock` is the source of truth — edit `pyproject.toml` and re-lock via `uv add` / `uv sync` rather than installing into `.venv` by hand. `requirements.txt` is a leftover from the old pip workflow and is no longer the dependency list; it is already out of date (missing `jupytext`, `nbformat`, `pyjwt`, `ruff`, and others).

`[tool.uv] package = false` — `src/` is a flat directory of scripts, not an installable package, so nothing is built or installed from this repo (see *How notebooks import shared code*).

### Running Python
The `python` and `jupyter` on `PATH` are system Python and lack the project's dependencies. Always go through the project env — `uv run <cmd>` or `.venv/bin/<cmd>` — for `doit`, `jupyter nbconvert`, and anything importing from `src/`. The `.venv` is not registered as a Jupyter kernelspec, so nothing auto-selects it.

### Code formatting
```bash
uv run black src/    # Format Python source files
```

## Architecture

### Content pipeline
Each post lives in `content/posts/<post-name>/` (a Hugo page bundle) and follows one of three patterns:

**Notebook-driven posts** (most common):
- `<post-name>.ipynb` — the source notebook (executed in place by `jupyter nbconvert`)
- `<post-name>.py` — optional jupytext pair of that notebook, in percent format; where it exists, this is the file to edit (see below)
- `frontmatter.md` — Hugo front matter only (title, slug, date, topics, feature, etc.)
- `dodo.py` combines these: `frontmatter.md` + exported `<post-name>.md` → `index.md`, then appends a `{{< post-files >}}` shortcode

**Template-driven posts**:
- `index_temp.md` contains `<!-- INSERT_<name>_HERE -->` comment placeholders
- `index_dep.txt` lists the markdown snippet files to inject (e.g. `00_df_info_markdown.md`)
- `src/build_index.py` assembles `index.md` by replacing each placeholder with the contents of the corresponding snippet file

**Plain hand-authored posts**:
- `index.md` written directly with full Hugo front matter and content (no notebook, no template); used for non-quantitative content such as setup guides and tutorials

A notebook is only picked up if it is named `<post-name>.ipynb` inside `content/posts/<post-name>/` — the directory name and notebook stem must match exactly. Running the pipeline leaves several generated companion files in the post directory (`.html`, `.pdf`, `.md`, `<post-name>_files/`, `.last_source_hash`, `.log`); these are build artifacts, not sources.

A `<post-name>.py` sitting next to the notebook is **not** a build artifact — `dodo.py` never runs `nbconvert --to script`. It is a jupytext-paired source file (`formats: ipynb,py:percent`, declared in the header comment at the top of the `.py`). Edit notebook content in the `.py` and let jupytext sync it across to the `.ipynb`; do not edit the `.ipynb` directly for paired posts, and never delete a `.py` as cleanup. Note that `doit` still executes and hashes the `.ipynb`, so a `.py` edit only triggers a re-run once jupytext has synced it.

`content/posts/post-ideas.md` is the backlog of ideas for future posts — a working note, not a post. Add new ideas there and remove or mark them as they are written. Its front matter (`draft: true` plus `build: render: never, list: never`) keeps Hugo from publishing it; leave that in place, since any loose `.md` in `content/posts/` would otherwise become a page.

`content/pages/` holds standalone pages (`about-me`, `links`, `projects-research`) that bypass the notebook pipeline entirely.

### How notebooks import shared code
Post notebooks bootstrap `sys.path` themselves rather than relying on an installed package:
1. Walk up three levels from the notebook's directory to the repo root, append `<root>/src` to `sys.path`
2. `from settings import config`, then append `config("SOURCE_DIR")` and pull the other path constants
3. Import helpers as flat modules — `from load_data import load_data`, `from plot_histogram import plot_histogram`

`src/` is a flat directory of single-purpose modules, not a package; the module name generally matches the single public function it exports. Adding a helper means adding `src/<name>.py` with a `<name>()` function. The one exception is `trend_following_strategy.py`, which exports the `TrendFollowingStrategy` class used by the multi-asset trend following posts. Every model parameter goes in its constructor, and its methods are `run()`, `report_stats()`, `report_plots()` and `sweep()`.

### Configuration
- `src/settings.py` is the single source of truth for all directory paths. It uses `python-decouple` and reads from `.env` at the repo root (`BASE_DIR / .env`). All path variables (`BASE_DIR`, `WEBSITES_DIR`, `CONTENT_DIR`, `POSTS_DIR`, `PAGES_DIR`, `PUBLIC_DIR`, `STATIC_DIR`, `SOURCE_DIR`, `DATA_DIR`, `DATA_MANUAL_DIR`, `BACKTESTS_DIR`, `OS_TYPE`) are defined in a `defaults` dict and exposed via `config(var_name)`; values from the `.env` file are merged on top of these defaults. `dodo.py` imports `config` and resolves all paths through it.
- Data directories (`Data/`, `Data_Manual/`) live one level up from the repo root, inside the shared `Websites/` parent.
- Backtest sweep outputs (results CSVs, per-run ZIPs) go in `Backtests/<strategy>/` under the same parent, via `config("BACKTESTS_DIR")`. Never write them into a post directory: Hugo publishes every file in a page bundle, so they would be copied into `public/`.
- Hugo config is split across `config/_default/`: `hugo.toml` (core), `params.toml` (Congo theme), `markup.toml`, `taxonomies.toml`, `menus.en.toml`, `languages.en.toml`, `module.toml`.
- API keys live in the gitignored `.env` and are read through `src/load_api_keys.py` (Nasdaq Data Link, Coinbase, Schwab, Polygon, Infura). Note that it resolves `config("ENV_PATH")`, which is not in the `settings.py` defaults dict — `ENV_PATH` must be set in `.env` for the import to succeed.

### URLs and taxonomy
- Permalinks (`hugo.toml`): posts resolve to `/posts/:slug/`, pages to `/:slug/`. Date-based URLs were used previously and are commented out.
- The only taxonomy is `topic = "topics"` (`taxonomies.toml`). Front matter uses `topics` (not `tags`/`categories`) and `feature` (not `image`) for the cover image — Congo conventions.
- `ignoreFiles = ['\.html$']` is set so Hugo does not treat the notebook/research HTML exports sitting next to content as pages. Do not remove it; Hugo 0.158+ also blocks `text/html` content via `security.allowContent`.
- Posts with math include `{{< katex >}}` at the end of `frontmatter.md`.

### Python source (`src/`)
Scripts are standalone and follow naming conventions:
- `yf_*`, `ndl_*`, `polygon_*`, `coinbase_*`, `databento_*` — data fetch/process per source (each typically has `_pull_data`, `_process_data`, `_month_end`, `_quarter_end` variants)
- `schwab_*` — Schwab brokerage integration (OAuth via `schwab_oauth.py`, order history via `schwab_order_history.py`)
- `coinbase_trading_bot.py`, `*_websocket.py` — live trading / streaming clients
- `plot_*` — visualization helpers (time series, bar, scatter, histogram, heatmap, regression, equity/drawdown, etc.)
- `backtest_*`, `create_signals.py`, `compute_daily_performance.py`, `analyze_trades.py`, `calc_*`, `add_rsi_ma_bb.py`, `calculate_rsi.py`, `strategy_harry_brown_perm_port.py` — signal generation, strategy backtests, and trade/PnL analysis
- `run_regression.py`, `summary_stats.py`, `sm_ols_summary_markdown.py`, `df_info*.py`, `pandas_set_decimal_places.py`, `round_to_nice_value.py`, `label_start_end_min_max.py` — statistics, formatting, and DataFrame utilities
- `build_index.py`, `list_posts_subdirs.py`, `export_track_md_deps.py` — content pipeline helpers invoked by `dodo.py`
- `extract_python_source.py` — slices a verbatim region out of a Python file (top-level def/class by name via `ast`, banner-comment section, or start/end line markers). Used by posts that walk through a source file, so code blocks are extracted at notebook-execution time instead of pasted in and left to go stale; raises `LookupError` when a target disappears
- `settings.py`, `load_api_keys.py` — shared config/credentials utilities

### Notebook change detection
`dodo.py` hashes code and markdown cells of each notebook (`notebook_source_hash()`). If the hash matches the stored `.last_source_hash` file, the notebook is skipped. This avoids re-executing expensive notebooks on every build. Outcomes (executed vs. skipped, with elapsed time) are appended to `<post-name>.log`. To force a re-run, delete the post's `.last_source_hash`.

Notebooks are executed **in place** (`jupyter nbconvert --execute --inplace`), so running the pipeline rewrites the `.ipynb` source with fresh outputs.

### Theme
Congo theme is installed as a git submodule under `themes/congo/`. Custom color overrides live in `assets/css/custom.css`.

### Deployment
GitHub Actions (`.github/workflows/hugo.yaml`) builds and deploys to GitHub Pages on push to `main` (or via `workflow_dispatch`). It caches Hugo's image processing output. The workflow uses Hugo 0.163.0 (extended), Node.js 24.16.0, Go 1.26.3, and Dart Sass 1.100.0, and checks out submodules recursively so the Congo theme is included.

CI sets up no Python and never runs `uv` or `doit` — it only runs `hugo`. The notebook pipeline is a local step: execute notebooks and commit the generated `index.md` and exports, or the deployed site will show stale content.

### Notes / gotchas
- The `doit deploy_site` task is currently commented out in `dodo.py`; commits and pushes are done manually.
- `task_copy_notebook_exports` writes notebook HTML to `static/posts/<slug>/<slug>.html` (not `public/`). Date-based paths are no longer used; the date in front matter is parsed but only to confirm it exists, not to construct the output path. It generates one subtask per directory containing a `<name>.ipynb`, and reads the slug out of `index.md` inside the action rather than at task-generation time — for a brand-new post neither `index.md` nor the HTML export exists yet when the task list is built. Because the slug is unknown at that point the task declares no `targets`; its up-to-date check rests on `file_dep` alone.
- The `{{< post-files >}}` shortcode (appended automatically by `task_build_post_indices` under a `## Code` heading) links to `<slug>.ipynb`, `<slug>.html`, and `<slug>.pdf` using `.Page.Slug`. The `slug` field in `frontmatter.md` must match the actual filenames in the post directory.
- `index.md` is a generated file for notebook- and template-driven posts. Edit `frontmatter.md` / the notebook / `index_temp.md` instead — edits to `index.md` are overwritten by `doit`.
- `task_build_post_indices` branches on which marker file exists (`index_temp.md` → template assembly, `frontmatter.md` → notebook concatenation), so a directory containing both will yield two tasks writing the same `index.md`.
- There is no test suite. `pyproject.toml` carries placeholder `[tool.pytest.ini_options]`, `[tool.ruff]`, and `[tool.ruff.lint]` tables with every option commented out, and `pytest` is not a dependency at all — so `black src/` remains the only code-quality step in practice, even though `ruff` is installed.
- The repo lives inside a Dropbox folder. Exclude `.venv/` from syncing or Dropbox will churn on thousands of files: `mkdir -p .venv && attr -s com.dropbox.ignored -V 1 .venv` (also noted at the bottom of `pyproject.toml`).
- In notebook/`.py` markdown cells, keep each heading (`##`, `###`, …) in its own `# %% [markdown]` cell, separate from the body text that follows it. The Congo theme omits a heading from the table of contents when it shares a markdown cell with body text.
