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
# Update 11/16/2026: Converted this post from a template-driven post to a notebook-driven one, so the code blocks are now rendered straight from `dodo.py` when the notebook runs rather than injected as snippets. Reordered the walkthrough to match the current task order, in which the tasks that write into `static/` run before `hugo`, and removed the advice to run `doit` twice for a new post. Added the complete `settings.py`.
#
# Update 8/6/2026: Brought the walkthrough back in line with the current `dodo.py`. Added the Markdown export and cell tag removal, the `frontmatter.md` branch of `task_build_post_indices`, and the `task_copy_projects_research_exports` task. Corrected the notebook exports and the Schwab callback to write into `static/` rather than `public/`, and noted that `task_deploy_site` is no longer active. Added sections on how `doit` works and on the shape of the pipeline, and every code block below is now extracted from `dodo.py` at build time rather than pasted in by hand.

# %% [markdown]
# ## Introduction

# %% [markdown]
# In this post, I'll cover the implementation of [doit](https://pydoit.org/) to automate the execution of Jupyter notebook files, Python scripts, and building the Hugo static site. Many of the concepts covered below were introduced in [FINM 32900 - Full-Stack Quantitative Finance](https://finmath.uchicago.edu/curriculum/degree-concentrations/financial-computing/finm-32900/). This course emphasized the "full stack" approach, including the following:
#
# * Use of GitHub
# * Virtual environments
# * Environment variables
# * Use of various data sources (particularly WRDS)
# * Processing/cleaning data
# * GitHub actions
# * Publishing data
# * Restricting access to GitHub hosted sites
#
# The pipeline has changed a fair amount since I first published this post, so what follows reflects the current `dodo.py`.

# %% [markdown]
# ## Motivation

# %% [markdown]
# The primary motivation for automation came from several realizations:
#
# 1. Setting directory variables would avoid any issues with managing where the static files were stored locally
# 2. I wanted to be able to pull updated data, execute Jupyter notebooks, and update the posts within my Hugo site without manual intervention
# 3. I like to include the HTML and PDF exports of the Jupyter notebooks, which required copying the exports into the static files of the website
# 4. I needed a system to build the "index.md" files that are present in each post directory, and automatically include Python code and functions (again, without copying/pasting or manual processes)

# %% [markdown]
# ## How doit Works

# %% [markdown]
# If you have used `make`, `doit` will feel familiar: you declare tasks, you declare what each task depends on and what it produces, and the tool works out what actually needs to run. The difference is that everything is plain Python rather than a separate makefile syntax.
#
# A task is any function in `dodo.py` whose name begins with `task_`. The function returns a dictionary describing the work, and the keys that matter here are:
#
# * `actions` — what to run. Either a shell command as a string, or a Python callable.
# * `file_dep` — the files the task reads. If none of them have changed, the task is skipped.
# * `targets` — the files the task writes. If a target is missing, the task runs.
# * `task_dep` — other tasks that must run first, used when the ordering is not implied by files alone.
# * `uptodate` — a custom check that returns `True` when the task can be skipped, for cases where file timestamps are not the right signal.
# * `verbosity` — `2` lets the task's own output through to the terminal, which is what makes the print statements below visible.
#
# The one piece of `doit` behavior worth knowing before reading any further is that a task function can `yield` several dictionaries instead of returning one. Each becomes an independent sub-task with its own name and its own dependencies. That is what makes the per-post tasks possible: rather than one task that loops over every post directory, there is one sub-task *per* post directory, so a change to a single notebook only re-runs that notebook.

# %% [markdown]
# ## The Pipeline

# %% [markdown]
# The tasks below run in this order, each one depending on the last:
#
# 1. `config` — create the content, pages, posts, and public directories if they don't exist
# 2. `list_posts_subdirs` — enumerate the post directories
# 3. `run_post_notebooks` — execute any notebook whose contents have changed
# 4. `export_post_notebooks` — convert each notebook to HTML, PDF, and Markdown
# 5. `build_post_indices` — assemble the `index.md` for each post
# 6. `copy_notebook_exports` — copy the notebook HTML exports into `static/posts/<slug>/`
# 7. `copy_projects_research_exports` — copy the research HTML into `static/projects-research/`
# 8. `create_schwab_callback` — write the Schwab OAuth callback page
# 9. `clean_public` — delete the previous Hugo output
# 10. `build_site` — run `hugo`

# %% [markdown]
# ## Python Imports

# %%
import re
import sys

from IPython.display import Markdown, display
from pathlib import Path

src_directory = str(Path.cwd().parents[2] / "src")
if src_directory not in sys.path:
    sys.path.append(src_directory)

from settings import config

BASE_DIR = config("BASE_DIR")
DATA_DIR = config("DATA_DIR")
SOURCE_DIR = config("SOURCE_DIR")

# %% [markdown]
# ## Python Functions

# %% [markdown]
# The notebook behind this post needs only one function. `extract_python_source` returns a verbatim slice of a Python source file, addressed either by the name of a top-level function or by the banner comment that opens a section. A second small helper wraps that slice in a code fence so it renders as a code block in the post.

# %%
from extract_python_source import extract_python_source

# %%
# The files this post walks through. Every code block below is sliced out of
# these files when the notebook runs, so the post cannot drift from the source.
DODO_PY = Path(BASE_DIR) / "dodo.py"
SETTINGS_PY = Path(SOURCE_DIR) / "settings.py"


def show_source(code: str) -> None:
    """Render a string of Python source as a python code block."""
    # Hugo expands shortcodes even inside code fences, so escape any that appear
    # in the source to have them rendered literally
    code = re.sub(r"\{\{<\s*(.*?)\s*>\}\}", r"{{</* \1 */>}}", code)
    # Use a fence longer than any backtick run inside the source
    longest = max((len(run) for run in re.findall(r"`+", code)), default=0)
    fence = "`" * max(3, longest + 1)
    display(Markdown(f"{fence}python\n{code}\n{fence}"))


# %% [markdown]
# ## dodo.py

# %% [markdown]
# The `dodo.py` file in the primary directory is referenced by `doit` and includes all imports, functions, environment variables, etc. as required to execute the desired code. My `dodo.py` is broken down as follows:
#
# Every code block in this section is sliced out of the live `dodo.py` when the notebook backing this post runs, using the `extract_python_source` helper above, which addresses each task by name and each opening section by its banner comment. This started as a correction: I had pasted the code in by hand, then changed `dodo.py` repeatedly without coming back to update the post, and it drifted badly. Extracting the code means a renamed task now fails the build with a `LookupError` instead of quietly leaving a stale listing here.

# %% [markdown]
# ### Imports

# %% [markdown]
# The initial imports are as follows:

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, section="Import Libraries", include_banner=True))

# %% [markdown]
# This first adds the `/src/` subdirectory to the path (required later on), and then imports any other required modules. I prefer to sort all imports alphabetically for easy reference and readability.
#
# The comment block at the end, along with the `doit.reporter` and `settings` imports, belongs to the custom reporter covered in the next section. That code came from the UChicago FINM 32900 course, and the credit to [Jeremy Bejarano](https://github.com/jmbejara) is kept inline so it travels with the code.

# %% [markdown]
# ### Print PyDoit Text in Green

# %% [markdown]
# Next, I use the following code to help differentiate the various outputs in the terminal when executing `doit`. `GreenReporter` subclasses the default console reporter and wraps each task line in green, so the task names stand out from whatever the tasks themselves write to stdout and stderr.
#
# This section also sets `DOIT_CONFIG`, which selects the SQLite backend and the location of the dependency database. The `SLURM_JOB_ID` check drops the colored reporter when running under a Slurm scheduler, where the escape codes would only clutter the job log:

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, section="Slurm Configuration", include_banner=True))

# %% [markdown]
# ### Set Directory Variables

# %% [markdown]
# Next, I establish the variables that reference some of the more important directories and subdirectories in the project:

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, section="Set directory variables", include_banner=True))

# %% [markdown]
# These directory variables are set from the `settings.py` file in the `/src/` directory. Setting these directory variables allows me to reference them at any point later on in the `dodo.py` file.

# %% [markdown]
# ### Helper Functions

# %% [markdown]
# The following are several helper functions that are referenced in the tasks. These are somewhat self explanatory, and are used by the task functions in the next section below:

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, section="Helper functions", include_banner=True))

# %% [markdown]
# ### Tasks

# %% [markdown]
# Next, we will look at the individual tasks that are being executed by `doit`.
#
# The config task creates the base directories for the Hugo site:

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_config"))

# %% [markdown]
# The `task_list_posts_subdirs` function is not strictly necessary. It was the starting point when I began building the `dodo.py` file, and I have kept it because the printed list of post directories is a useful sanity check at the top of every run:

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_list_posts_subdirs"))

# %% [markdown]
# The `task_run_post_notebooks` function performs the following actions:
#
# 1. Finds all of the "post" subdirectories
# 2. In each "post" directory, it executes the jupyter notebook file (if found) that has the same name as the post
# 3. The hash of the code and markdown cells in the notebook is also checked, and if the hash has not changed since the last run, then it skips executing the notebook
# 4. After the notebook is executed (or not), the log is updated with the date and action

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_run_post_notebooks"))

# %% [markdown]
# Next, the `task_export_post_notebooks` function exports the executed jupyter notebook to HTML, PDF, and Markdown formats. The HTML and PDF exports are what get linked at the bottom of each post; the Markdown export is what becomes the body of the post itself (see `task_build_post_indices` below).
#
# All three exports pass through `TagRemovePreprocessor`. Any cell tagged `remove_input` has its source stripped from the export while its output is kept. I use this for cells that build a sentence of narrative prose around a computed figure, where the number belongs in the post but the f-string that produced it does not. It is also how the code blocks in this post are produced: each one is the output of a tagged cell that calls `extract_python_source`.
#
# The two cleanup helpers run in between: `clean_notebook_md_files` clears out the `_files` directory from any previous Markdown export before the new one is written, and `clean_pdf_export_pngs` removes the temporary images nbconvert leaves behind after the PDF export.

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_export_post_notebooks"))

# %% [markdown]
# The `task_build_post_indices` function builds the `index.md` file within each "post" directory. There are two ways a post can be assembled, and the task branches on whichever marker file it finds in the directory:
#
# * **Template-driven posts** have an `index_temp.md` file. This is a hand-written template containing the Hugo front matter, the prose, and a set of `<!-- INSERT_<name>_HERE -->` placeholder comments. Alongside it, an `index_dep.txt` file lists the markdown snippets that fill those placeholders. `build_index.py` does the substitution.
# * **Notebook-driven posts** have a `frontmatter.md` file, which holds nothing but the Hugo front matter. The body of the post is the Markdown export of the notebook produced by `task_export_post_notebooks` above, and the two are simply concatenated.
#
# Notebook-driven posts are what I use for most writing now, since it means the post and the analysis are the same file and cannot fall out of sync. The template-driven branch is still in `dodo.py` because a handful of older posts still use it, but I am converting those as I revisit them — this post was one of them.

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_build_post_indices"))

# %% [markdown]
# Note that the notebook-driven branch appends a `## Code` heading and a `post-files` shortcode to the end of every generated `index.md`. That shortcode is what renders the links to the `.ipynb`, `.html`, and `.pdf` exports at the bottom of each post, and it builds those links from the `slug` in the front matter — so the slug has to match the actual filenames in the post directory.
#
# The two branches are not mutually exclusive in the code, so a directory containing both an `index_temp.md` and a `frontmatter.md` would yield two tasks writing the same `index.md`. In practice each post uses one or the other.
#
# For the template-driven branch, the dependencies are established within the jupyter notebook for each post, so `index_dep.txt` is rewritten every time the notebook is executed. Here is an example of the file being created and then appended to by the [`export_track_md_deps`](/posts/reusable-extensible-python-functions-financial-data-analysis/#export_track_md_deps) function:
#
# ```python
# # Create file to track markdown dependencies
# dep_file = Path("index_dep.txt")
# dep_file.write_text("")
#
# # Copy this <!-- INSERT_01_VIX_Stats_By_Year_HERE --> to index_temp.md
# export_track_md_deps(dep_file=dep_file, md_filename="01_VIX_Stats_By_Year.md", content=vix_stats_by_year.to_markdown(floatfmt=".2f"))
#
# # Copy this <!-- INSERT_02_VVIX_DF_Info_HERE --> to index_temp.md
# export_track_md_deps(dep_file=dep_file, md_filename="02_VVIX_DF_Info.md", content=df_info_markdown(vix))
#
# # Copy this <!-- INSERT_11_Net_Profit_Percent_HERE --> to index_temp.md
# export_track_md_deps(dep_file=dep_file, md_filename="11_Net_Profit_Percent.md", content=net_profit_percent_str)
# ```
#
# The `task_copy_notebook_exports` function copies the HTML exports generated above into `static/posts/<slug>/`, where Hugo will pick them up as static assets.
#
# The reason for the extra copy is that the exports live next to the content they were generated from, inside each post directory. Hugo would otherwise treat those `.html` files as pages in their own right, so my `hugo.toml` sets:
#
# ```toml
# ignoreFiles = ['\.html$']
# ```
#
# That keeps the exports from being rendered as pages, but it also means they never reach the built site on their own — hence copying them into `static/`. (As of Hugo v0.158+, `security.allowContent` blocks `text/html` content as well.)
#
# The ordering matters here. `hugo` copies `static/` into `public/` as part of the build, so this task and the two that follow it have to finish before `task_build_site` runs. An earlier version of this pipeline ran them *after* the build, which meant a brand new notebook export did not appear on the site until the next run.

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_copy_notebook_exports"))

# %% [markdown]
# The `task_copy_projects_research_exports` function does the same thing for the HTML files that back the projects and research page. Those are not notebook exports tied to a post, so they get copied wholesale from the page directory into `static/projects-research/`.

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_copy_projects_research_exports"))

# %% [markdown]
# The `task_create_schwab_callback` function creates a simple HTML file that will read the authorization code when using OAuth with the Schwab API.

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_create_schwab_callback"))

# %% [markdown]
# The `task_clean_public` function removes the public directory within the static site. This is necessary to clean out any stale files or directories left over from a previous build. It depends on `create_schwab_callback`, the last of the tasks that write into `static/`, so everything Hugo needs is in place before the old output is thrown away.

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_clean_public"))

# %% [markdown]
# The `task_build_site` function builds the Hugo static site. It runs last, for the reason given above.

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_build_site"))

# %% [markdown]
# There is one more task in the file, `task_deploy_site`, which prompts for a commit message, stages and commits everything, and pushes to GitHub. **It is currently commented out** — I do my commits and pushes manually — but I am leaving it in the file for reference:

# %% tags=["remove_input"]
show_source(extract_python_source(DODO_PY, name="task_deploy_site"))

# %% [markdown]
# As (likely) expected, a good portion of the above code was generated by ChatGPT - somewhere ~ 50%-75%. The balance was generated by myself or modified using the base code provided. Importantly, the general idea of automating the entire process within Hugo and processing the post subdirectories is original (as far as I know).
#
# Taken together, the sections above are the whole of `dodo.py`. The complete `settings.py` file follows.

# %% [markdown]
# ## settings.py

# %% [markdown]
# The `settings.py` file in the `/src/` directory is where the directory variables used by `dodo.py` are defined. It builds a dictionary of default paths relative to the repository root, merges in any values from the `.env` file, and exposes the result through `config()`:

# %% tags=["remove_input"]
show_source(SETTINGS_PY.read_text().rstrip())

# %% [markdown]
# ## Executing doit

# %% [markdown]
# To execute `doit`, simply run:
#
#     $ doit
#
# in the terminal after changing to the high level directory.
#
# Alternatively, you can list the individual tasks with:
#
#     $ doit list
#
# and then execute individually, such as:
#
#     $ doit build_post_indices
#
# And finally, `doit` can be forced to execute all tasks with:
#
#     $ doit --always-execute
#
# or an individual task with:
#
#     $ doit --always-execute build_post_indices

# %% [markdown]
# ## References

# %% [markdown]
# 1. [doit documentation](https://pydoit.org/)
# 2. [doit — task definition and basics](https://pydoit.org/tasks.html)
# 3. [doit — dependencies and targets](https://pydoit.org/dependencies.html)
# 4. [doit — command line interface](https://pydoit.org/cmd-run.html)
# 5. [Jeremy Bejarano on GitHub](https://github.com/jmbejara)
