#!/usr/bin/env python3
"""Find files with matching names and safely remove selected copies."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
import tkinter as tk
import unicodedata
from collections import defaultdict
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


NAME_SUFFIXES = re.compile(r"(?:\s*[-_.(\[]?\s*(?:copy|duplicate|dup)\s*[)\]]?\s*|\s*\(\d+\)\s*)$", re.IGNORECASE)
TRACK_PREFIX = re.compile(r"^\s*\d{1,3}\s*[-_.]?\s*")
SEPARATORS = re.compile(r"[\W_]+", re.UNICODE)


def match_key(path: Path) -> str:
    """Return a normalized key, ignoring extensions, track numbers, and copy suffixes."""
    name = unicodedata.normalize("NFKC", path.stem).casefold().strip()
    previous = None
    while name and name != previous:
        previous = name
        name = NAME_SUFFIXES.sub("", name).strip(" ._-()[]")
    name = TRACK_PREFIX.sub("", name)
    return SEPARATORS.sub(" ", name).strip()


def send_to_trash(path: Path) -> None:
    """Use the desktop trash when available, with a permanent-delete fallback."""
    try:
        from send2trash import send2trash

        send2trash(str(path))
        return
    except ImportError:
        pass

    gio = shutil.which("gio")
    if gio:
        subprocess.run([gio, "trash", str(path)], check=True)
    else:
        path.unlink()


class DuplicateChecker(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Duplicate Checker")
        self.geometry("980x650")
        self.minsize(720, 460)

        self.folder_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Choose a folder to scan.")
        self.groups: dict[str, list[Path]] = {}
        self.item_paths: dict[str, Path] = {}
        self.keep_items: set[str] = set()
        self.scan_button: ttk.Button
        self.delete_button: ttk.Button
        self.keep_one_button: ttk.Button
        self._build_ui()

    def _build_ui(self) -> None:
        outer = ttk.Frame(self, padding=12)
        outer.pack(fill="both", expand=True)

        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(0, 10))
        ttk.Label(controls, text="Folder:").pack(side="left")
        ttk.Entry(controls, textvariable=self.folder_var).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(controls, text="Browse...", command=self.choose_folder).pack(side="left")
        self.scan_button = ttk.Button(controls, text="Scan", command=self.start_scan)
        self.scan_button.pack(side="left", padx=(8, 0))

        help_text = "Matching ignores file extensions and common copy suffixes. Select files to remove; selected files go to Trash when possible."
        ttk.Label(outer, text=help_text, wraplength=900).pack(anchor="w", pady=(0, 8))

        tree_frame = ttk.Frame(outer)
        tree_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tree_frame, columns=("kind", "path"), show="tree headings", selectmode="extended")
        self.tree.heading("#0", text="Duplicate group / file")
        self.tree.heading("kind", text="Status")
        self.tree.heading("path", text="Location")
        self.tree.column("#0", width=360, anchor="w")
        self.tree.column("kind", width=110, anchor="center")
        self.tree.column("path", width=460, anchor="w")
        self.tree.tag_configure("group", font=("TkDefaultFont", 10, "bold"))
        self.tree.tag_configure("delete", foreground="#a22")
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<Double-1>", self.toggle_keep)
        self.tree.bind("<Return>", self.toggle_keep)

        bottom = ttk.Frame(outer)
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Label(bottom, textvariable=self.status_var).pack(side="left", fill="x", expand=True)
        self.keep_one_button = ttk.Button(bottom, text="Keep one, remove extras", command=self.keep_one_remove_extras, state="disabled")
        self.keep_one_button.pack(side="left", padx=6)
        ttk.Button(bottom, text="Toggle selected", command=self.toggle_selected).pack(side="left", padx=6)
        self.delete_button = ttk.Button(bottom, text="Move selected to Trash", command=self.delete_selected, state="disabled")
        self.delete_button.pack(side="left")

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(title="Choose folder to scan")
        if folder:
            self.folder_var.set(folder)
            self.start_scan()

    def start_scan(self) -> None:
        folder = Path(self.folder_var.get()).expanduser()
        if not folder.is_dir():
            messagebox.showerror("Folder not found", "Choose an existing folder first.")
            return
        self.scan_button.configure(state="disabled")
        self.delete_button.configure(state="disabled")
        self.keep_one_button.configure(state="disabled")
        self.status_var.set("Scanning files...")
        threading.Thread(target=self.scan_folder, args=(folder,), daemon=True).start()

    def scan_folder(self, folder: Path) -> None:
        found: dict[str, list[Path]] = defaultdict(list)
        try:
            for root, directories, filenames in os.walk(folder):
                directories[:] = [directory for directory in directories if directory not in {".git", "node_modules"}]
                for filename in filenames:
                    path = Path(root) / filename
                    key = match_key(path)
                    if key:
                        found[key].append(path)
        except OSError as error:
            self.after(0, lambda scan_error=error: self.scan_failed(scan_error))
            return
        duplicates = {key: sorted(paths, key=lambda item: str(item).casefold()) for key, paths in found.items() if len(paths) > 1}
        self.after(0, lambda: self.show_results(duplicates))

    def scan_failed(self, error: OSError) -> None:
        self.scan_button.configure(state="normal")
        self.status_var.set("Scan failed.")
        messagebox.showerror("Scan failed", str(error))

    def show_results(self, groups: dict[str, list[Path]]) -> None:
        self.groups = groups
        self.item_paths.clear()
        self.keep_items.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)

        for key, paths in sorted(groups.items()):
            group_id = self.tree.insert("", "end", text=f"{key} ({len(paths)} matches)", values=("Group", ""), tags=("group",))
            for path in paths:
                item_id = self.tree.insert(group_id, "end", text=path.name, values=("KEEP", str(path)))
                self.item_paths[item_id] = path
            self.tree.item(group_id, open=True)

        total = sum(len(paths) for paths in groups.values())
        self.scan_button.configure(state="normal")
        self.keep_one_button.configure(state="normal" if groups else "disabled")
        if groups:
            self.status_var.set(f"Found {len(groups)} duplicate groups ({total} files). Double-click a file or select it and toggle to mark it for deletion.")
        else:
            self.status_var.set("No duplicate filenames found in this folder. Try a folder containing the original and copied files.")
        self.refresh_delete_button()

    def keep_one_remove_extras(self) -> None:
        extras = [path for paths in self.groups.values() for path in paths[1:]]
        if not extras:
            return
        answer = messagebox.askyesno(
            "Remove duplicate files",
            f"Keep the first file in each group and move {len(extras)} extra file(s) to Trash?\n\n"
            "The first file is chosen alphabetically by full path.",
        )
        if not answer:
            return
        errors: list[str] = []
        for path in extras:
            try:
                send_to_trash(path)
            except OSError as error:
                errors.append(f"{path}: {error}")
        if errors:
            messagebox.showerror("Some files were not removed", "\n".join(errors[:8]))
        self.start_scan()

    def toggle_keep(self, _event: object = None) -> None:
        selected = self.tree.selection()
        if selected:
            self.toggle_items(selected)

    def toggle_selected(self) -> None:
        self.toggle_items(self.tree.selection())

    def toggle_items(self, item_ids: tuple[str, ...]) -> None:
        for item_id in item_ids:
            if item_id not in self.item_paths:
                continue
            if item_id in self.keep_items:
                self.keep_items.remove(item_id)
                self.tree.set(item_id, "kind", "KEEP")
                self.tree.item(item_id, tags=())
            else:
                self.keep_items.add(item_id)
                self.tree.set(item_id, "kind", "DELETE")
                self.tree.item(item_id, tags=("delete",))
        self.refresh_delete_button()

    def refresh_delete_button(self) -> None:
        count = len(self.keep_items)
        self.delete_button.configure(state="normal" if count else "disabled", text=f"Move {count} selected to Trash" if count else "Move selected to Trash")

    def delete_selected(self) -> None:
        paths = [self.item_paths[item_id] for item_id in self.keep_items if item_id in self.item_paths]
        if not paths:
            return
        answer = messagebox.askyesno("Confirm removal", f"Move {len(paths)} file(s) to Trash?\n\nNothing marked KEEP will be touched.")
        if not answer:
            return
        errors: list[str] = []
        for path in paths:
            try:
                send_to_trash(path)
            except OSError as error:
                errors.append(f"{path}: {error}")
        if errors:
            messagebox.showerror("Some files were not removed", "\n".join(errors[:8]))
        self.start_scan()


if __name__ == "__main__":
    DuplicateChecker().mainloop()