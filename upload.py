#!/usr/bin/env python3
"""Add files to the Physics Notes site. Keep this script in the repository folder."""
import json, re, shutil, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 100 * 1024 * 1024  # GitHub rejects larger files


def read_courses(root):
    """Return the course names from _data/courses.yml."""
    courses = []
    for line in (root / "_data" / "courses.yml").read_text(encoding="utf-8").splitlines():
        inline = re.match(r"\s*courses:\s*\[(.*)\]", line)
        item = re.match(r"\s*-\s+(?!semester:)(.+)", line)
        found = inline[1].split(",") if inline else [item[1]] if item else []
        courses += [c.strip().strip("\"'") for c in found if c.strip()]
    return courses


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "file"


def read_folders(root, course):
    """Return the subfolders that already exist for a course."""
    folder = root / "files" / slug(course)
    return sorted(p.name for p in folder.glob("*") if p.is_dir())


def add_files(root, files, course, subfolder=""):
    """Copy files to files/<course>/<subfolder>/."""
    target_dir = root / "files" / slug(course)
    if subfolder.strip():
        target_dir /= slug(subfolder)
    target_dir.mkdir(parents=True, exist_ok=True)
    created, skipped = [], []
    for source in map(Path, files):
        target = target_dir / (slug(source.stem) + source.suffix.lower())
        if target.exists():
            skipped.append(f"{source.name}: already on the site")
        elif source.stat().st_size > MAX_BYTES:
            skipped.append(f"{source.name}: larger than 100 MB")
        else:
            shutil.copy2(source, target)
            created.append(target)
    return created, skipped


def save_info(root, paths, text):
    """Add the info text for each path to _data/info.yml."""
    info = root / "_data" / "info.yml"
    old = info.read_text(encoding="utf-8") if info.exists() else ""
    if old and not old.endswith("\n"):
        old += "\n"
    for path in paths:
        key = path.relative_to(root / "files").as_posix()
        old += f"{json.dumps(key)}: {json.dumps(text, ensure_ascii=False)}\n"
    info.write_text(old, encoding="utf-8")


def main():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    window = tk.Tk()
    window.title("Upload notes")
    try:
        courses = read_courses(ROOT)
    except OSError:
        courses = []
    if not courses:
        messagebox.showerror("No courses", "Put this script in the folder that contains _data/courses.yml.")
        return
    files = []
    chosen = tk.StringVar(value=courses[0])

    sub = tk.StringVar()

    def show_folders(*_):
        sub.set("")
        sub_box.config(values=read_folders(ROOT, chosen.get()))

    info = tk.StringVar()

    def select():
        picked = filedialog.askopenfilenames(filetypes=[("PDF", "*.pdf"), ("All files", "*")])
        if picked:
            files[:] = picked
            label.config(text="\n".join(Path(f).name for f in files))

    def upload():
        if not files:
            messagebox.showinfo("Upload", "Select files first.")
            return
        created, skipped = add_files(ROOT, files, chosen.get(), sub.get())
        if info.get().strip():
            save_info(ROOT, created, info.get().strip())
            info.set("")
        message = [f"Added {len(created)} file(s) to {chosen.get()}."] + skipped
        messagebox.showinfo("Upload", "\n".join(message))
        files.clear()
        sub_box.config(values=read_folders(ROOT, chosen.get()))
        label.config(text="No files selected")

    frame = ttk.Frame(window, padding=20)
    frame.pack(fill="both", expand=True)
    ttk.Button(frame, text="Select files", command=select).pack(anchor="w")
    label = ttk.Label(frame, text="No files selected")
    label.pack(anchor="w", pady=8)
    ttk.Label(frame, text="Course").pack(anchor="w")
    ttk.Combobox(frame, textvariable=chosen, values=courses, state="readonly", width=42).pack(anchor="w")
    ttk.Label(frame, text="Subfolder (optional: pick one or type a new name)").pack(anchor="w", pady=(8, 0))
    sub_box = ttk.Combobox(frame, textvariable=sub, width=42)
    sub_box.pack(anchor="w")
    chosen.trace_add("write", show_folders)
    show_folders()
    ttk.Label(frame, text="Info (optional, e.g. author)").pack(anchor="w", pady=(8, 0))
    ttk.Entry(frame, textvariable=info, width=44).pack(anchor="w")
    ttk.Button(frame, text="Upload", command=upload).pack(anchor="w", pady=(8, 0))
    window.mainloop()


if __name__ == "__main__":
    main()
