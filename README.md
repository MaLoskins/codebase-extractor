# Codebase Extractor

## What this is

This repository contains a Python script (`codebase-extractor.py`) and helper installer scripts for Linux/WSL and Git Bash. Together, they let me turn the extractor into a permanent system command called `codebase-extractor`.

---

## What it does

The extractor traverses any directory and generates a **structured Markdown file** that includes:

* A **tree representation** of the codebase
* The **full source of all relevant code files**, automatically formatted with syntax highlighting
* Respect for ignore lists (common junk, large binary files, dependencies, build artifacts, etc.)

By default, the extractor excludes most non-code files, but it **does include `.env` files and any hardcoded secrets if they exist**. This means I need to be careful with what I share — the extractor will faithfully dump them unless I explicitly tell it not to.

---

## How I use it

I run the extractor against any project I’m working on when I need a **complete, structured view of the codebase** in Markdown.

This Markdown output is perfect for dropping into **LLMs like Claude, GPT, and Gemini** — especially Gemini with its massive context window. I use it to:

* Quickly audit large codebases
* Ask an LLM to find bugs, suggest optimisations, or explain flows
* Run queries against **the whole project** without manually picking files

If there are files I don’t want included (e.g., `.env`, credentials, giant logs), I use the `-i` (ignore) flag. Example:

```bash
codebase-extractor ./ -i .env,secrets.json,*.log
```

---

## Built-in Ignore Rules

The extractor is designed to **skip files and directories that are never part of a standard codebase** (dependencies, caches, binaries, media, etc.).

Here are some of the primary ignores:

### Ignored Directories

```
__pycache__, documentation, tests, node_modules, venv, .venv,
data, dist, build, .git, workspace, .pytest_cache, coverage,
htmlcov, .tox, .mypy_cache, .idea, .vscode, target, bin, obj
```

### Ignored Files

```
package-lock.json, yarn.lock, requirements.txt,
.dockerignore, Dockerfile,
LICENSE, README.md, CHANGELOG.md
```

### Ignored File Extensions

```
.csv, .json, .pt, .md, .npy, .db, .parquet, .sqlite,
.png, .jpg, .jpeg, .gif, .bmp, .svg, .ico, .webp,
.zip, .tar, .gz, .rar, .7z,
.pdf, .doc, .docx, .xls, .xlsx, .ppt, .pptx,
.mp3, .mp4, .avi, .mov, .wav,
.exe, .dll, .so, .dylib, .log, .tmp
```

These rules mean the extractor naturally **focuses on code files** and avoids clutter from data dumps, media assets, compiled binaries, or package caches.

You can **add to these ignores** with the `-i` flag or override them entirely with the `--include` flag.

---

## How to add the command

### WSL / Linux

From the repo folder:

```bash
./add-command-wsl.sh            # install in copy mode (safe)
./add-command-wsl.sh --symlink  # symlink to repo file instead
./add-command-wsl.sh --uninstall # remove
```

### Git Bash (Windows)

From the repo folder:

```bash
./add-command-win-git-bash.sh            # install in copy mode (safe)
./add-command-win-git-bash.sh --symlink  # symlink/launcher to repo file
./add-command-win-git-bash.sh --uninstall # remove
```

Once installed, I can run:

```bash
codebase-extractor <directory>
```

from anywhere on my system.

---

## Abilities

* Generate a **Markdown snapshot** of any project’s directory structure + source files
* Skip irrelevant junk automatically (dependencies, builds, caches, binaries, media, docs, etc.)
* Control output with:

  * `-o <file>` → custom output filename
  * `-i <files,dirs,exts>` → ignore specific items
  * `--include` → only include listed files
  * `--max-size` → skip large files (default 300KB)
  * `--show-defaults` → print built-in ignore rules
* Works on **Linux, WSL, and Git Bash on Windows**
* Output is **ready for LLMs** — entire codebase in a single Markdown file

⚠️ **Warning:** Sensitive files (`.env`, API keys, hardcoded secrets) are included unless ignored. Always review or filter before sharing the output with others or uploading to an LLM.

