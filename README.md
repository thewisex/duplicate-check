# Duplicate Checker

Run the GUI with:

```bash
python3 duplicate_checker.py
```

Choose a folder and click **Scan**. The app searches recursively, groups files by case-insensitive filename while ignoring extensions, and recognizes common suffixes such as `copy`, `duplicate`, and `(1)`. Each group shows its frequency. Select files and use **Toggle selected** to mark copies for deletion. The deletion action moves files to the desktop Trash when `send2trash` or `gio` is available.