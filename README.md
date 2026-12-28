# Duplicate Checker

Duplicate Checker is a small Tkinter desktop utility that scans a selected folder and groups files whose names look alike after normalization. It lets you mark files for removal or keep the first alphabetically listed item in each group.

> **Important:** This is a filename-based helper, not a byte-for-byte duplicate finder. It does not compare file contents or hashes. Files with different content or formats can be grouped together. Review every proposed removal carefully.

## Project introduction

The application provides a graphical way to find repeated or similarly named files within a directory tree and choose which ones to move to Trash.

## What it does

- Recursively scans a folder for filenames.
- Normalizes names by case-folding and Unicode normalization, and ignores extensions, numeric track prefixes, common copy suffixes, and separators.
- Groups files with the same normalized name.
- Allows manual selection of files to remove or a shortcut that keeps the first path alphabetically and marks the rest.
- Uses the desktop Trash when `send2trash` or `gio` is available; otherwise it permanently unlinks selected files.

## Why it was developed

The project is intended to make it easier to spot likely copied files and clean them up from a chosen folder.

## Objectives

- Find likely filename duplicates without modifying files during the scan.
- Show the paths in each group so users can review them.
- Require confirmation before moving selected files to Trash or deleting them.
- Prefer the system Trash where a supported trash integration is available.

## Key features

- Folder picker and recursive scan on a background thread.
- Case-insensitive and Unicode-normalized name matching.
- Ignores file extensions, common `copy`/`duplicate`/`dup` suffixes, and a leading numeric track prefix.
- Expandable duplicate groups with full paths and KEEP/DELETE status.
- **Toggle selected**, **Keep one, remove extras**, and **Move selected to Trash** actions.
- Confirmation dialogs and error reporting for failed removals.

## How it works

`duplicate_checker.py` walks the selected directory with `os.walk`, excluding only directories named `.git` and `node_modules`. For each filename it derives a key from the normalized stem; it does not read or hash file contents. Matching groups are sorted by full path. The default keep-one action keeps the first path alphabetically and submits the others to the Trash helper.

## Real-world applications

Use it to review likely copy-name collisions in a downloads or media folder. It is not suitable for automatically deleting files or for confirming that two files have identical contents.

## Who can use it

Linux desktop users with Python 3 and Tkinter. For the safest recovery behavior, use it in a desktop session with a working Trash integration.

## Technology stack

- Python 3
- Tkinter and `ttk` for the GUI
- Python standard library: `os`, `pathlib`, `threading`, `unicodedata`, `re`, and `collections`
- Optional `send2trash` Python package or `gio` command for Trash support

## System requirements

- Python 3.
- Tkinter for Python 3.
- A graphical desktop session.
- Optional: `send2trash` or `gio` to move files to Trash.

## Installation

On Debian/Kali:

```bash
sudo apt update
sudo apt install -y python3 python3-tk git
git clone https://github.com/thewisex/duplicate-check.git ~/duplicate-check
cd ~/duplicate-check
python3 duplicate_checker.py
```

The app has no required third-party Python packages. To install the optional `send2trash` integration in a virtual environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install send2trash
.venv/bin/python duplicate_checker.py
```

If `send2trash` is unavailable, the app uses `gio trash` when `gio` is installed. If neither is available, it permanently deletes selected files.

## Getting started

Launch the program, choose a small test folder, and select **Scan**. Review the paths and names in each group before selecting any removal action.

## Step-by-step usage

1. Start `python3 duplicate_checker.py`.
2. Choose **Browse...** to select a folder. Selecting one starts a scan immediately; you can also enter a folder path and press **Scan**.
3. Expand each result group and review the complete file paths.
4. By default, each file is marked **KEEP**. Double-click a file or select it and choose **Toggle selected** to mark it **DELETE**.
5. To mark all but one file in each group, choose **Keep one, remove extras**. The first file is chosen alphabetically by full path, not by content, date, or quality.
6. Choose **Move selected to Trash** to review and confirm the selected removals.
7. Cancel the confirmation to keep all files. After a successful action, the app scans the folder again.

## Practical examples

- A folder containing `notes.pdf` and `notes (1).txt` may show both in one group because extensions and copy suffixes are ignored. They may be different documents; inspect them before removal.
- `02 - Intro.mp3` and `Intro (copy).ogg` may normalize to a similar key. The app does not verify that their audio content matches.
- Start with a temporary folder containing harmless test files to learn the selection and Trash behavior.

## Project structure

```text
duplicate-check/
├── duplicate_checker.py   # Tkinter interface, filename matching, and Trash actions
└── README.md
```

## Configuration

There is no settings file or command-line configuration. Choose the folder to scan in the GUI. Only `.git` and `node_modules` directories are excluded from recursive scanning.

## Troubleshooting

- **`No module named tkinter`:** Install the distribution's Tkinter package, such as `python3-tk`.
- **Files are grouped even though they may differ:** Matching is based on normalized filenames only and intentionally ignores extensions and certain suffixes. Review contents manually.
- **Files are permanently deleted:** Check whether `send2trash` is installed in the active Python environment or `gio` is available. If neither is available, the fallback is `Path.unlink()`.
- **A removal fails:** The app displays an error. Check write permissions and whether the file still exists.
- **Scan is slow:** The scan walks the entire chosen tree except `.git` and `node_modules`; try a narrower directory.

## Security considerations

The application works locally and does not send scanned paths or file contents over the network. Its removal action is destructive: it asks for confirmation, but the Trash fallback can become permanent deletion when neither `send2trash` nor `gio` is available. Choose a narrow folder, inspect every path, and maintain a backup before cleanup. The keep-one shortcut chooses by alphabetical path only and must not be used as an automatic quality or content decision.

## Current limitations

- Filename heuristics can produce false positives and false negatives.
- File contents, hashes, sizes, and modification times are not compared.
- Keep-one selects the alphabetically first path, regardless of which copy is newest or best.
- If no Trash provider is available, selected files are permanently unlinked.
- The scan does not exclude other large or generated folders beyond `.git` and `node_modules`.

## Future roadmap

No roadmap is published. Suggestions can be filed as issues; they are not commitments.

## Contributing

Use temporary test directories and disposable files when testing removal behavior. Include Python version, operating system, and sanitized reproduction steps in bug reports. Never test deletion against important files or user data.

## License

No `LICENSE` file is present. Do not assume permission to redistribute or modify this code; obtain permission from the applicable copyright holder.

## Author and maintainer

Maintainer: [thewisex](https://github.com/thewisex). See repository history for recorded changes.
