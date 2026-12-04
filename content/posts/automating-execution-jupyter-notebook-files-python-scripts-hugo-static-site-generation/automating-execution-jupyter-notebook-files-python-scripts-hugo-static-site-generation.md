## Post Updates

Update 11/16/2026: Converted this post from a template-driven post to a notebook-driven one, so the code blocks are now rendered straight from `dodo.py` when the notebook runs rather than injected as snippets. Reordered the walkthrough to match the current task order, in which the tasks that write into `static/` run before `hugo`, and removed the advice to run `doit` twice for a new post. Added the complete `settings.py`.

Update 8/6/2026: Brought the walkthrough back in line with the current `dodo.py`. Added the Markdown export and cell tag removal, the `frontmatter.md` branch of `task_build_post_indices`, and the `task_copy_projects_research_exports` task. Corrected the notebook exports and the Schwab callback to write into `static/` rather than `public/`, and noted that `task_deploy_site` is no longer active. Added sections on how `doit` works and on the shape of the pipeline, and every code block below is now extracted from `dodo.py` at build time rather than pasted in by hand.

## Introduction

In this post, I'll cover the implementation of [doit](https://pydoit.org/) to automate the execution of Jupyter notebook files, Python scripts, and building the Hugo static site. Many of the concepts covered below were introduced in [FINM 32900 - Full-Stack Quantitative Finance](https://finmath.uchicago.edu/curriculum/degree-concentrations/financial-computing/finm-32900/). This course emphasized the "full stack" approach, including the following:

* Use of GitHub
* Virtual environments
* Environment variables
* Use of various data sources (particularly WRDS)
* Processing/cleaning data
* GitHub actions
* Publishing data
* Restricting access to GitHub hosted sites

The pipeline has changed a fair amount since I first published this post, so what follows reflects the current `dodo.py`.

## Motivation

The primary motivation for automation came from several realizations:

1. Setting directory variables would avoid any issues with managing where the static files were stored locally
2. I wanted to be able to pull updated data, execute Jupyter notebooks, and update the posts within my Hugo site without manual intervention
3. I like to include the HTML and PDF exports of the Jupyter notebooks, which required copying the exports into the static files of the website
4. I needed a system to build the "index.md" files that are present in each post directory, and automatically include Python code and functions (again, without copying/pasting or manual processes)

## How doit Works

If you have used `make`, `doit` will feel familiar: you declare tasks, you declare what each task depends on and what it produces, and the tool works out what actually needs to run. The difference is that everything is plain Python rather than a separate makefile syntax.

A task is any function in `dodo.py` whose name begins with `task_`. The function returns a dictionary describing the work, and the keys that matter here are:

* `actions` — what to run. Either a shell command as a string, or a Python callable.
* `file_dep` — the files the task reads. If none of them have changed, the task is skipped.
* `targets` — the files the task writes. If a target is missing, the task runs.
* `task_dep` — other tasks that must run first, used when the ordering is not implied by files alone.
* `uptodate` — a custom check that returns `True` when the task can be skipped, for cases where file timestamps are not the right signal.
* `verbosity` — `2` lets the task's own output through to the terminal, which is what makes the print statements below visible.

The one piece of `doit` behavior worth knowing before reading any further is that a task function can `yield` several dictionaries instead of returning one. Each becomes an independent sub-task with its own name and its own dependencies. That is what makes the per-post tasks possible: rather than one task that loops over every post directory, there is one sub-task *per* post directory, so a change to a single notebook only re-runs that notebook.

## The Pipeline

The tasks below run in this order, each one depending on the last:

1. `config` — create the content, pages, posts, and public directories if they don't exist
2. `list_posts_subdirs` — enumerate the post directories
3. `run_post_notebooks` — execute any notebook whose contents have changed
4. `export_post_notebooks` — convert each notebook to HTML, PDF, and Markdown
5. `build_post_indices` — assemble the `index.md` for each post
6. `copy_notebook_exports` — copy the notebook HTML exports into `static/posts/<slug>/`
7. `copy_projects_research_exports` — copy the research HTML into `static/projects-research/`
8. `create_schwab_callback` — write the Schwab OAuth callback page
9. `clean_public` — delete the previous Hugo output
10. `build_site` — run `hugo`

## Python Imports


```python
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
```

## Python Functions

The notebook behind this post needs only one function. `extract_python_source` returns a verbatim slice of a Python source file, addressed either by the name of a top-level function or by the banner comment that opens a section. A second small helper wraps that slice in a code fence so it renders as a code block in the post.


```python
from extract_python_source import extract_python_source
```


```python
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
```

## dodo.py

The `dodo.py` file in the primary directory is referenced by `doit` and includes all imports, functions, environment variables, etc. as required to execute the desired code. My `dodo.py` is broken down as follows:

Every code block in this section is sliced out of the live `dodo.py` when the notebook backing this post runs, using the `extract_python_source` helper above, which addresses each task by name and each opening section by its banner comment. This started as a correction: I had pasted the code in by hand, then changed `dodo.py` repeatedly without coming back to update the post, and it drifted badly. Extracting the code means a renamed task now fails the build with a `LookupError` instead of quietly leaving a stale listing here.

### Imports

The initial imports are as follows:


```python
#######################################
## Import Libraries
#######################################

import sys

## Make sure the src folder is in the path
sys.path.insert(1, "./src/")

import re
import shutil
import subprocess
import time
import yaml

from colorama import Fore, Style, init
from datetime import datetime
from os import environ, getcwd, path
from pathlib import Path

# Code from lines 29-75 referenced from the UChicago
# FINM 32900 - Full-Stack Quantitative Finance course
# Credit to Jeremy Bejarano
# https://github.com/jmbejara

## Custom reporter: Print PyDoit Text in Green
# This is helpful because some tasks write to sterr and pollute the output in
# the console. I don't want to mute this output, because this can sometimes
# cause issues when, for example, LaTeX hangs on an error and requires
# presses on the keyboard before continuing. However, I want to be able
# to easily see the task lines printed by PyDoit. I want them to stand out
# from among all the other lines printed to the console.

from doit.reporter import ConsoleReporter
from settings import config
```


This first adds the `/src/` subdirectory to the path (required later on), and then imports any other required modules. I prefer to sort all imports alphabetically for easy reference and readability.

The comment block at the end, along with the `doit.reporter` and `settings` imports, belongs to the custom reporter covered in the next section. That code came from the UChicago FINM 32900 course, and the credit to [Jeremy Bejarano](https://github.com/jmbejara) is kept inline so it travels with the code.

### Print PyDoit Text in Green

Next, I use the following code to help differentiate the various outputs in the terminal when executing `doit`. `GreenReporter` subclasses the default console reporter and wraps each task line in green, so the task names stand out from whatever the tasks themselves write to stdout and stderr.

This section also sets `DOIT_CONFIG`, which selects the SQLite backend and the location of the dependency database. The `SLURM_JOB_ID` check drops the colored reporter when running under a Slurm scheduler, where the escape codes would only clutter the job log:


```python
#######################################
## Slurm Configuration
#######################################

try:
    in_slurm = environ["SLURM_JOB_ID"] is not None
except:
    in_slurm = False

class GreenReporter(ConsoleReporter):
    def write(self, stuff, **kwargs):
        doit_mark = stuff.split(" ")[0].ljust(2)
        task = " ".join(stuff.split(" ")[1:]).strip() + "\n"
        output = (
            Fore.GREEN
            + doit_mark
            + f" {path.basename(getcwd())}: "
            + task
            + Style.RESET_ALL
        )
        self.outstream.write(output)

if not in_slurm:
    DOIT_CONFIG = {
        "reporter": GreenReporter,
        # other config here...
        # "cleanforget": True, # Doit will forget about tasks that have been cleaned.
        "backend": "sqlite3",
        "dep_file": "./.doit-db.sqlite",
    }
else:
    DOIT_CONFIG = {
        "backend": "sqlite3", 
        "dep_file": "./.doit-db.sqlite"
    }
init(autoreset=True)
```


### Set Directory Variables

Next, I establish the variables that reference some of the more important directories and subdirectories in the project:


```python
#######################################
## Set directory variables
#######################################

BASE_DIR = config("BASE_DIR")
CONTENT_DIR = config("CONTENT_DIR")
POSTS_DIR = config("POSTS_DIR")
PAGES_DIR = config("PAGES_DIR")
PUBLIC_DIR = config("PUBLIC_DIR")
STATIC_DIR = config("STATIC_DIR")
SOURCE_DIR = config("SOURCE_DIR")
DATA_DIR = config("DATA_DIR")
DATA_MANUAL_DIR = config("DATA_MANUAL_DIR")
```


These directory variables are set from the `settings.py` file in the `/src/` directory. Setting these directory variables allows me to reference them at any point later on in the `dodo.py` file.

### Helper Functions

The following are several helper functions that are referenced in the tasks. These are somewhat self explanatory, and are used by the task functions in the next section below:


```python
#######################################
## Helper functions
#######################################

def copy_file(origin_path, destination_path, mkdir=True):
    """Create a Python action for copying a file."""

    def _copy_file():
        origin = Path(origin_path)
        dest = Path(destination_path)
        if mkdir:
            dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, dest)

    return _copy_file

def extract_front_matter(index_path):
    """Extract front matter as a dict from a Hugo index.md file."""
    text = index_path.read_text()
    match = re.search(r"(?s)^---(.*?)---", text)
    if match:
        return yaml.safe_load(match.group(1))
    return {}

def notebook_source_hash(notebook_path):
    """Compute a SHA-256 hash of the notebook's code and markdown cells. This includes all whitespace and comments."""
    import nbformat
    import hashlib

    with open(notebook_path, "r", encoding="utf-8") as f:
        nb = nbformat.read(f, as_version=4)

    relevant_cells = [
        cell["source"]
        for cell in nb.cells
        if cell.cell_type in {"code", "markdown"}
    ]
    full_content = "\n".join(relevant_cells)
    return hashlib.sha256(full_content.encode("utf-8")).hexdigest()

def clean_pdf_export_pngs(subdir, notebook_name):
    """Remove .png files created by nbconvert during PDF export."""
    pattern = f"{notebook_name}_*_*.png"
    deleted = False
    for file in subdir.glob(pattern):
        print(f"🧹 Removing nbconvert temp image: {file}")
        file.unlink()
        deleted = True
    if not deleted:
        print(f"✅ No temp PNGs to remove for {notebook_name}")

def clean_notebook_md_files(subdir, notebook_name):
    """Remove the _files directory created by nbconvert during Markdown export."""
    files_dir = subdir / f"{notebook_name}_files"
    if files_dir.exists():
        shutil.rmtree(files_dir)
        print(f"🧹 Removed {files_dir}")
    else:
        print(f"✅ No _files directory to remove for {notebook_name}")
```


### Tasks

Next, we will look at the individual tasks that are being executed by `doit`.

The config task creates the base directories for the Hugo site:


```python
def task_config():
    """Create empty directories for content, page, post, and public if they don't exist"""
    return {
        "actions": ["ipython ./src/settings.py"],
        "file_dep": ["./src/settings.py"],
        "targets": [CONTENT_DIR, PAGES_DIR, POSTS_DIR, PUBLIC_DIR],
        "verbosity": 2,
        "clean": [],  # Don't clean these files by default.
    }
```


The `task_list_posts_subdirs` function is not strictly necessary. It was the starting point when I began building the `dodo.py` file, and I have kept it because the printed list of post directories is a useful sanity check at the top of every run:


```python
def task_list_posts_subdirs():
    """Create a list of the subdirectories of the posts directory"""
    return {
        "actions": ["python ./src/list_posts_subdirs.py"],
        "file_dep": ["./src/settings.py"],
        # "targets": [POSTS_DIR],
        "verbosity": 2,
        "clean": [],  # Don't clean these files by default.
    }
```


The `task_run_post_notebooks` function performs the following actions:

1. Finds all of the "post" subdirectories
2. In each "post" directory, it executes the jupyter notebook file (if found) that has the same name as the post
3. The hash of the code and markdown cells in the notebook is also checked, and if the hash has not changed since the last run, then it skips executing the notebook
4. After the notebook is executed (or not), the log is updated with the date and action


```python
def task_run_post_notebooks():
    """Execute notebooks that match their subdirectory names and only when code or markdown content has changed"""
    for subdir in POSTS_DIR.iterdir():
        if not subdir.is_dir():
            continue

        notebook_path = subdir / f"{subdir.name}.ipynb"
        if not notebook_path.exists():
            continue  # ✅ Skip subdirs with no matching notebook

        hash_file = subdir / f"{subdir.name}.last_source_hash"
        log_file = subdir / f"{subdir.name}.log"
        
        def source_has_changed(path=notebook_path, hash_path=hash_file, log_path=log_file):
            current_hash = notebook_source_hash(path)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if hash_path.exists():
                old_hash = hash_path.read_text().strip()
                if current_hash != old_hash:
                    print(f"🔁 Change detected in {path.name}")
                    return False  # needs re-run

                # ✅ No change → log as skipped
                with log_path.open("a") as log:
                    log.write(f"[{timestamp}] ⏩ Skipped (no changes): {path.name}\n")
                print(f"⏩ No change in hash for {path.name}")
                return True

            # 🆕 No previous hash → must run
            print(f"🆕 No previous hash found for {path.name}")
            return False
        
        def run_and_log(path=notebook_path, hash_path=hash_file, log_path=log_file):
            start_time = time.time()
            subprocess.run([
                "jupyter", "nbconvert",
                "--execute",
                "--to", "notebook",
                "--inplace",
                "--log-level=ERROR",
                str(path)
            ], check=True)
            elapsed = round(time.time() - start_time, 2)

            new_hash = notebook_source_hash(path)
            hash_path.write_text(new_hash)
            print(f"✅ Saved new hash for {path.name}")

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_msg = f"[{timestamp}] ✅ Executed {path.name} in {elapsed}s\n"
            with log_path.open("a") as f:
                f.write(log_msg)

            print(log_msg.strip())

        yield {
            "name": subdir.name,
            "actions": [run_and_log],
            "file_dep": [notebook_path],
            "uptodate": [source_has_changed],
            "verbosity": 2,
        }
```


Next, the `task_export_post_notebooks` function exports the executed jupyter notebook to HTML, PDF, and Markdown formats. The HTML and PDF exports are what get linked at the bottom of each post; the Markdown export is what becomes the body of the post itself (see `task_build_post_indices` below).

All three exports pass through `TagRemovePreprocessor`. Any cell tagged `remove_input` has its source stripped from the export while its output is kept. I use this for cells that build a sentence of narrative prose around a computed figure, where the number belongs in the post but the f-string that produced it does not. It is also how the code blocks in this post are produced: each one is the output of a tagged cell that calls `extract_python_source`.

The two cleanup helpers run in between: `clean_notebook_md_files` clears out the `_files` directory from any previous Markdown export before the new one is written, and `clean_pdf_export_pngs` removes the temporary images nbconvert leaves behind after the PDF export.


```python
def task_export_post_notebooks():
    """Export executed notebooks to HTML, PDF, and Markdown and clean temp PNGs"""
    for subdir in POSTS_DIR.iterdir():
        if not subdir.is_dir():
            continue

        notebook_name = subdir.name
        notebook_path = subdir / f"{notebook_name}.ipynb"
        html_output = subdir / f"{notebook_name}.html"
        pdf_output = subdir / f"{notebook_name}.pdf"
        md_output = subdir / f"{notebook_name}.md"
        
        if not notebook_path.exists():
            continue

        # Cells tagged "remove_input" contribute narrative prose that quotes computed
        # figures, so only their rendered output belongs in the post - not the source.
        remove_input = (
            "--TagRemovePreprocessor.enabled=True "
            "--TagRemovePreprocessor.remove_input_tags=remove_input"
        )

        yield {
            "name": notebook_name,
            "actions": [
                f"jupyter nbconvert --to=html --log-level=WARN {remove_input} --output={notebook_name} --output-dir={subdir} {notebook_path}",
                f"jupyter nbconvert --to=pdf --log-level=WARN {remove_input} --output={notebook_name} --output-dir={subdir} {notebook_path}",
                (clean_notebook_md_files, [subdir, notebook_name]),
                f"jupyter nbconvert --to=markdown --log-level=WARN {remove_input} --output={notebook_name} --output-dir={subdir} {notebook_path}",
                (clean_pdf_export_pngs, [subdir, notebook_name]),
            ],
            "file_dep": [notebook_path],
            "targets": [html_output, pdf_output, md_output],
            "verbosity": 2,
            "clean": [],  # Don't clean these files by default.
        }
```


The `task_build_post_indices` function builds the `index.md` file within each "post" directory. There are two ways a post can be assembled, and the task branches on whichever marker file it finds in the directory:

* **Template-driven posts** have an `index_temp.md` file. This is a hand-written template containing the Hugo front matter, the prose, and a set of `<!-- INSERT_<name>_HERE -->` placeholder comments. Alongside it, an `index_dep.txt` file lists the markdown snippets that fill those placeholders. `build_index.py` does the substitution.
* **Notebook-driven posts** have a `frontmatter.md` file, which holds nothing but the Hugo front matter. The body of the post is the Markdown export of the notebook produced by `task_export_post_notebooks` above, and the two are simply concatenated.

Notebook-driven posts are what I use for most writing now, since it means the post and the analysis are the same file and cannot fall out of sync. The template-driven branch is still in `dodo.py` because a handful of older posts still use it, but I am converting those as I revisit them — this post was one of them.


```python
def task_build_post_indices():
    for subdir in POSTS_DIR.iterdir():
        """Run build_index.py in each post subdirectory to generate index.md."""
        if subdir.is_dir() and (subdir / "index_temp.md").exists():

            script_path = SOURCE_DIR / "build_index.py"

            def run_script(subdir=subdir):
                subprocess.run(
                    ["python", str(script_path)],
                    cwd=subdir,
                    check=True
                )

            yield {
                "name": subdir.name,
                "actions": [run_script],
                "file_dep": [
                    subdir / "index_temp.md",
                    subdir / "index_dep.txt",
                    script_path,
                ],
                "targets": [subdir / "index.md"],
                "verbosity": 2,
                "clean": [],  # Don't clean these files by default.
            }

        """Combine the Jupyter notebook Markdown export with the frontmatter.md file in each post subdirectory to generate index.md."""
        if subdir.is_dir() and (subdir / "frontmatter.md").exists():
            frontmatter_path = subdir / "frontmatter.md"
            nb_md_path = subdir / f"{subdir.name}.md"
            index_path = subdir / "index.md"

            def build_index(frontmatter=frontmatter_path, nb_md=nb_md_path, index=index_path):
                content = frontmatter.read_text().rstrip() + "\n\n" + nb_md.read_text().lstrip()
                content = content.rstrip() + "\n\n## Code\n\n{{</* post-files */>}}\n"
                index.write_text(content)

            yield {
                "name": subdir.name,
                "actions": [build_index],
                "file_dep": [frontmatter_path, nb_md_path],
                "targets": [index_path],
                "task_dep": [f"export_post_notebooks:{subdir.name}"],
                "verbosity": 2,
                "clean": [],  # Don't clean these files by default.
            }
```


Note that the notebook-driven branch appends a `## Code` heading and a `post-files` shortcode to the end of every generated `index.md`. That shortcode is what renders the links to the `.ipynb`, `.html`, and `.pdf` exports at the bottom of each post, and it builds those links from the `slug` in the front matter — so the slug has to match the actual filenames in the post directory.

The two branches are not mutually exclusive in the code, so a directory containing both an `index_temp.md` and a `frontmatter.md` would yield two tasks writing the same `index.md`. In practice each post uses one or the other.

For the template-driven branch, the dependencies are established within the jupyter notebook for each post, so `index_dep.txt` is rewritten every time the notebook is executed. Here is an example of the file being created and then appended to by the [`export_track_md_deps`](/posts/reusable-extensible-python-functions-financial-data-analysis/#export_track_md_deps) function:

```python
# Create file to track markdown dependencies
dep_file = Path("index_dep.txt")
dep_file.write_text("")

# Copy this <!-- INSERT_01_VIX_Stats_By_Year_HERE --> to index_temp.md
export_track_md_deps(dep_file=dep_file, md_filename="01_VIX_Stats_By_Year.md", content=vix_stats_by_year.to_markdown(floatfmt=".2f"))

# Copy this <!-- INSERT_02_VVIX_DF_Info_HERE --> to index_temp.md
export_track_md_deps(dep_file=dep_file, md_filename="02_VVIX_DF_Info.md", content=df_info_markdown(vix))

# Copy this <!-- INSERT_11_Net_Profit_Percent_HERE --> to index_temp.md
export_track_md_deps(dep_file=dep_file, md_filename="11_Net_Profit_Percent.md", content=net_profit_percent_str)
```

The `task_copy_notebook_exports` function copies the HTML exports generated above into `static/posts/<slug>/`, where Hugo will pick them up as static assets.

The reason for the extra copy is that the exports live next to the content they were generated from, inside each post directory. Hugo would otherwise treat those `.html` files as pages in their own right, so my `hugo.toml` sets:

```toml
ignoreFiles = ['\.html$']
```

That keeps the exports from being rendered as pages, but it also means they never reach the built site on their own — hence copying them into `static/`. (As of Hugo v0.158+, `security.allowContent` blocks `text/html` content as well.)

The ordering matters here. `hugo` copies `static/` into `public/` as part of the build, so this task and the two that follow it have to finish before `task_build_site` runs. An earlier version of this pipeline ran them *after* the build, which meant a brand new notebook export did not appear on the site until the next run.


```python
def task_copy_notebook_exports():
    """Copy notebook HTML exports into the Hugo static/posts/<slug>/ folders"""
    for subdir in POSTS_DIR.iterdir():
        if subdir.is_dir():
            notebook_file = subdir / f"{subdir.name}.ipynb"
            html_file = subdir / f"{subdir.name}.html"
            index_md = subdir / "index.md"

            # Gate on the notebook rather than on the export and index.md: for a
            # brand-new post those two are produced earlier in this same run, so
            # testing them here - while the task list is still being built - would
            # silently skip the post.
            if not notebook_file.exists():
                continue

            def copy_html(src=html_file, index=index_md, name=subdir.name):
                # Extract slug and date from front matter
                front_matter = extract_front_matter(index)
                slug = front_matter.get("slug", name)
                date_str = front_matter.get("date")
                if not date_str:
                    print(f"⏩ Skipped {src.name}: no date in front matter")
                    return

                # Old functionality to format path based on date
                # # Format path like: public/YYYY/MM/DD/slug/
                # date_obj = datetime.fromisoformat(date_str)
                # public_path = PUBLIC_DIR / f"{date_obj:%Y/%m/%d}" / slug
                # target_path = public_path / f"{slug}.html"

                # New functionality to ignore date and just use slug
                # Format path like: static/posts/slug/
                dest = STATIC_DIR / "posts" / slug / f"{slug}.html"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
                print(f"✅ Copied {src} → {dest}")

            yield {
                "name": subdir.name,
                "actions": [copy_html],
                # No "targets": the slug, and so the destination path, is only
                # known once index.md has been generated - which happens after
                # this task list is built. file_dep alone drives the up-to-date
                # check, and the copy itself is cheap and idempotent.
                "file_dep": [html_file, index_md],
                "task_dep": ["build_post_indices"],
                "verbosity": 2,
                "clean": [],  # Don't clean these files by default.
            }
```


The `task_copy_projects_research_exports` function does the same thing for the HTML files that back the projects and research page. Those are not notebook exports tied to a post, so they get copied wholesale from the page directory into `static/projects-research/`.


```python
def task_copy_projects_research_exports():
    """Copy all HTML files from the projects-research page to the Hugo static/ folder"""
    src_dir = PAGES_DIR / "projects-research"
    dest_dir = STATIC_DIR / "projects-research"

    html_files = list(src_dir.glob("*.html"))
    if not html_files:
        return  # Skip if no HTML files found

    def copy_all_html():
        dest_dir.mkdir(parents=True, exist_ok=True)
        for html_file in html_files:
            dest_path = dest_dir / html_file.name
            shutil.copy2(html_file, dest_path)
            print(f"✅ Copied {html_file} → {dest_path}")

    return {
        "actions": [copy_all_html],
        "file_dep": html_files,
        "targets": [dest_dir / f.name for f in html_files],
        "task_dep": ["copy_notebook_exports"],
        "verbosity": 2,
        "clean": [],  # Don't clean these files by default.
    }
```


The `task_create_schwab_callback` function creates a simple HTML file that will read the authorization code when using OAuth with the Schwab API.


```python
def task_create_schwab_callback():
    """Create a Schwab callback URL by creating /static/schwab_callback/index.html and placing the html code in it"""
    def create_callback():
        callback_path = STATIC_DIR / "schwab_callback" / "index.html"
        callback_path.parent.mkdir(parents=True, exist_ok=True)
        html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <title>Schwab OAuth Code</title>
    <script>
        const params = new URLSearchParams(window.location.search);
        const code = params.get("code");
        document.write("<h1>Authorization Code:</h1><p>" + code + "</p>");
    </script>
</head>
<body></body>
</html>"""
        with open(callback_path, "w") as f:
            f.write(html)
        print(f"✅ Created Schwab callback page at {callback_path}")

    return {
        "actions": [create_callback],
        "task_dep": ["copy_projects_research_exports"],
        "verbosity": 2,
        "clean": [],  # Don't clean these files by default.
    }
```


The `task_clean_public` function removes the public directory within the static site. This is necessary to clean out any stale files or directories left over from a previous build. It depends on `create_schwab_callback`, the last of the tasks that write into `static/`, so everything Hugo needs is in place before the old output is thrown away.


```python
def task_clean_public():
    """Remove the Hugo public directory before rebuilding the site."""
    def remove_public():
        if PUBLIC_DIR.exists():
            shutil.rmtree(PUBLIC_DIR)
            print(f"🧹 Deleted {PUBLIC_DIR}")
        else:
            print(f"ℹ️  {PUBLIC_DIR} does not exist, nothing to delete.")
    return {
        "actions": [remove_public],
        "task_dep": ["create_schwab_callback"],
        "verbosity": 2,
        "clean": [],  # Don't clean these files by default.
    }
```


The `task_build_site` function builds the Hugo static site. It runs last, for the reason given above.


```python
def task_build_site():
    """Build the Hugo static site.

    Runs last: `hugo` copies static/ into public/, so every task that writes
    into static/ has to have finished before this point or its output misses
    the build and only lands in public/ on the following run.
    """
    return {
        "actions": ["hugo"],
        "task_dep": ["clean_public"],
        "verbosity": 2,
        "clean": [],  # Don't clean these files by default.
    }
```


There is one more task in the file, `task_deploy_site`, which prompts for a commit message, stages and commits everything, and pushes to GitHub. **It is currently commented out** — I do my commits and pushes manually — but I am leaving it in the file for reference:


```python
# def task_deploy_site():
#     """Prompt for a commit message and push to GitHub"""
#     def commit_and_push():
#         message = input("What is the commit message? ")
#         if not message.strip():
#             print("❌ Commit message cannot be empty.")
#             return 1  # signal failure

#         # Stage and commit all changes
#         subprocess.run(["git", "add", "."], check=True)
#         subprocess.run(["git", "commit", "-am", message], check=True)
#         print("✅ All files committed. Run 'git push' to push to GitHub.")
        
#         subprocess.run(["git", "push"], check=True)
#         print("✅ Pushed to GitHub.")

#     return {
#         "actions": [commit_and_push],
#         "task_dep": ["build_site"],
#         "verbosity": 2,
#         "clean": [],  # Don't clean these files by default.
#     }
```


As (likely) expected, a good portion of the above code was generated by ChatGPT - somewhere ~ 50%-75%. The balance was generated by myself or modified using the base code provided. Importantly, the general idea of automating the entire process within Hugo and processing the post subdirectories is original (as far as I know).

Taken together, the sections above are the whole of `dodo.py`. The complete `settings.py` file follows.

## settings.py

The `settings.py` file in the `/src/` directory is where the directory variables used by `dodo.py` are defined. It builds a dictionary of default paths relative to the repository root, merges in any values from the `.env` file, and exposes the result through `config()`:


````python
"""
Load project configurations from .env files or from the command line.

Provides easy access to paths and credentials used in the project.
Meant to be used as an imported module.

If `settings.py` is run on its own, it will create the appropriate
directories.

For information about the rationale behind decouple and this module,
see https://pypi.org/project/python-decouple/

Note that decouple mentions that it will help to ensure that
the project has "only one configuration module to rule all your instances."
This is achieved by putting all the configuration into the `.env` file.
You can have different sets of variables for difference instances,
such as `.env.development` or `.env.production`. You would only
need to copy over the settings from one into `.env` to switch
over to the other configuration, for example.
"""

from decouple import RepositoryEnv
from decouple import config as _config
from pandas import to_datetime
from pathlib import Path
from platform import system

########################################################
## Helper functions
########################################################


# OS type
def get_os():
    os_name = system()
    if os_name == "Windows":
        return "windows"
    elif os_name == "Darwin":
        return "nix"
    elif os_name == "Linux":
        return "nix"
    else:
        return "unknown"


## File paths
def if_relative_make_abs(path):
    """If a relative path is given, make it absolute, assuming
    that it is relative to the project root directory (BASE_DIR)

    Example
    -------
    ```
    >>> if_relative_make_abs(Path('_data'))
    WindowsPath('C:/Users/jdoe/GitRepositories/cookiecutter_chartbook/_data')

    >>> if_relative_make_abs(Path("C:/Users/jdoe/GitRepositories/cookiecutter_chartbook/_output"))
    WindowsPath('C:/Users/jdoe/GitRepositories/cookiecutter_chartbook/_output')
    ```
    """
    path = Path(path)
    if path.is_absolute():
        abs_path = path.resolve()
    else:
        abs_path = (defaults["BASE_DIR"] / path).resolve()
    return abs_path


########################################################
## Define defaults dictionary and load .env file
########################################################

# Absolute path to root directory of the project
BASE_DIR = Path(__file__).absolute().parent.parent
WEBSITES_DIR = BASE_DIR.parent

# Initialize the dictionary to hold all the settings
defaults = {
    "BASE_DIR": BASE_DIR,
    "WEBSITES_DIR": WEBSITES_DIR,
    "CONTENT_DIR": if_relative_make_abs(BASE_DIR / "content"),
    "POSTS_DIR": if_relative_make_abs(BASE_DIR / "content/posts"),
    "PAGES_DIR": if_relative_make_abs(BASE_DIR / "content/pages"),
    "PUBLIC_DIR": if_relative_make_abs(BASE_DIR / "public"),
    "STATIC_DIR": if_relative_make_abs(BASE_DIR / "static"),
    "SOURCE_DIR": if_relative_make_abs(BASE_DIR / "src"),
    "DATA_DIR": if_relative_make_abs(WEBSITES_DIR / "Data"),
    "DATA_MANUAL_DIR": if_relative_make_abs(WEBSITES_DIR / "Data_Manual"),
    "BACKTESTS_DIR": if_relative_make_abs(WEBSITES_DIR / "Backtests"),
    "OS_TYPE": get_os(),
}

# Load .env file and append to defaults
env_file = RepositoryEnv(BASE_DIR / ".env")

# Append each key-value pair from the .env file to the defaults dictionary
for key, value in env_file.data.items():
    defaults[key] = value


def config(
    var_name,
    default=None,
    cast=None,
):
    if var_name in defaults:
        var = defaults[var_name]
        if default is not None:
            raise ValueError(
                f"Default for {var_name} already exists. Check your settings.py file."
            )
        if cast is not None:
            # Allows for re-emphasizing the type of the variable
            # but does not allow for changing the type of the variable
            # if the variable is defined in the settings.py file
            if type(cast(var)) is not type(var):
                raise ValueError(
                    f"Type for {var_name} is already set. Check your settings.py file."
                )
    else:
        # If the variable is not defined in the settings.py file, raise an error
        raise Exception(
            f"{var_name} is not defined in settings.py. Please add it to the settings.py file."
        )
    return var


def create_directories():
    config("DATA_DIR").mkdir(parents=True, exist_ok=True)
    config("DATA_MANUAL_DIR").mkdir(parents=True, exist_ok=True)
    config("BACKTESTS_DIR").mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    create_directories()
````


## Executing doit

To execute `doit`, simply run:

    $ doit

in the terminal after changing to the high level directory.

Alternatively, you can list the individual tasks with:

    $ doit list

and then execute individually, such as:

    $ doit build_post_indices

And finally, `doit` can be forced to execute all tasks with:

    $ doit --always-execute

or an individual task with:

    $ doit --always-execute build_post_indices

## References

1. [doit documentation](https://pydoit.org/)
2. [doit — task definition and basics](https://pydoit.org/tasks.html)
3. [doit — dependencies and targets](https://pydoit.org/dependencies.html)
4. [doit — command line interface](https://pydoit.org/cmd-run.html)
5. [Jeremy Bejarano on GitHub](https://github.com/jmbejara)
