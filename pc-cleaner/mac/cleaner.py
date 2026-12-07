"""PC Cleaner - safe junk cleaner for Windows (no registry cleaning, no personal files).
Deletes only the contents of well-known cache/temp folders. Files in use are skipped.
"""
import os, glob, shutil, threading, ctypes, sys, subprocess

IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
if IS_WIN:
    from ctypes import wintypes


def is_admin():
    if not IS_WIN:
        return True  # Mac version only touches your own user folders, no admin needed
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _env(name):
    return os.environ.get(name, "")


def mac_categories():
    home = os.path.expanduser("~")
    lib = os.path.join(home, "Library")
    return {
        "App caches (close apps first)": dict(paths=[os.path.join(lib, "Caches")], admin=False, default=True,
                                              note="~/Library/Caches. Apps rebuild them"),
        "App logs": dict(paths=[os.path.join(lib, "Logs")], admin=False, default=True, note="~/Library/Logs"),
        "Crash reports": dict(paths=[os.path.join(lib, "Logs", "DiagnosticReports")], admin=False, default=True,
                              note="Old crash logs"),
        "Xcode build cache": dict(paths=[os.path.join(lib, "Developer", "Xcode", "DerivedData")], admin=False,
                                  default=False, note="Only if you use Xcode"),
        "Chrome cache (close Chrome first)": dict(
            paths=[os.path.join(lib, "Application Support", "Google", "Chrome", "*", "Service Worker", "CacheStorage"),
                   os.path.join(lib, "Application Support", "Google", "Chrome", "*", "GPUCache")],
            admin=False, default=False, note="Cache only. Passwords, history, logins are NOT touched"),
        "Trash": dict(paths=[], admin=False, default=True, note="Empties the Trash (Finder may ask permission)",
                      special="trash"),
    }


def categories():
    if IS_MAC:
        return mac_categories()
    return win_categories()


def win_categories():
    """name -> dict(paths=[glob patterns whose CONTENTS are deleted], admin=bool, note=str, default=bool)"""
    local = _env("LOCALAPPDATA")
    win = _env("SystemRoot") or r"C:\Windows"
    chrome = os.path.join(local, "Google", "Chrome", "User Data", "*")
    edge = os.path.join(local, "Microsoft", "Edge", "User Data", "*")
    return {
        "User Temp files": dict(paths=[_env("TEMP"), os.path.join(local, "Temp")], admin=False, default=True,
                                note="Your %TEMP% folder"),
        "Windows Temp": dict(paths=[os.path.join(win, "Temp")], admin=True, default=True,
                             note="C:\\Windows\\Temp (needs Administrator)"),
        "Prefetch": dict(paths=[os.path.join(win, "Prefetch")], admin=True, default=False,
                         note="Does not speed up PC; apps may open slightly slower once"),
        "Windows Update download cache": dict(paths=[os.path.join(win, "SoftwareDistribution", "Download")], admin=True,
                                              default=True, note="Re-downloaded if needed"),
        "Crash dumps & error reports": dict(paths=[os.path.join(local, "CrashDumps"),
                                                   os.path.join(local, "Microsoft", "Windows", "WER"),
                                                   os.path.join(_env("ProgramData"), "Microsoft", "Windows", "WER")],
                                            admin=False, default=True, note="Old crash logs"),
        "Thumbnail cache": dict(paths=[os.path.join(local, "Microsoft", "Windows", "Explorer")],
                                admin=False, default=True, note="Explorer rebuilds thumbnails automatically",
                                only="thumbcache_*.db"),
        "DirectX shader cache": dict(paths=[os.path.join(local, "D3DSCache")], admin=False, default=False,
                                     note="Games may stutter once while it rebuilds"),
        "Chrome cache (close Chrome first)": dict(
            paths=[os.path.join(chrome, "Cache"), os.path.join(chrome, "Code Cache"), os.path.join(chrome, "GPUCache")],
            admin=False, default=False, note="Cache only. Passwords, history, logins are NOT touched"),
        "Edge cache (close Edge first)": dict(
            paths=[os.path.join(edge, "Cache"), os.path.join(edge, "Code Cache"), os.path.join(edge, "GPUCache")],
            admin=False, default=False, note="Cache only. Passwords, history, logins are NOT touched"),
        "Recycle Bin": dict(paths=[], admin=False, default=True, note="Empties the Recycle Bin", special="recycle"),
    }


# ---------- recycle bin (Windows API) ----------
class SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("i64Size", ctypes.c_longlong), ("i64NumItems", ctypes.c_longlong)]


def recycle_size():
    if not IS_WIN:
        return 0
    info = SHQUERYRBINFO()
    info.cbSize = ctypes.sizeof(info)
    try:
        ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        return int(info.i64Size)
    except Exception:
        return 0


def recycle_empty():
    if IS_WIN:
        # NOCONFIRMATION | NOPROGRESSUI | NOSOUND
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7)


# ---------- generic scan / clean ----------
def _expand(patterns):
    out = []
    for p in patterns:
        if not p:
            continue
        out.extend(glob.glob(p))
    seen, res = set(), []
    for p in out:
        k = os.path.normcase(os.path.abspath(p))
        if k not in seen and os.path.isdir(p):
            seen.add(k)
            res.append(p)
    return res


def _targets(cat):
    """list of file/dir paths inside the category roots that would be deleted"""
    items = []
    for root in _expand(cat["paths"]):
        try:
            names = os.listdir(root)
        except Exception:
            continue
        only = cat.get("only")
        for n in names:
            if only:
                import fnmatch
                if not fnmatch.fnmatch(n.lower(), only.lower()):
                    continue
            items.append(os.path.join(root, n))
    return items


def _size(path):
    total = 0
    try:
        if os.path.islink(path) or os.path.isfile(path):
            return os.path.getsize(path)
        for dp, dn, fn in os.walk(path, onerror=lambda e: None):
            for f in fn:
                try:
                    fp = os.path.join(dp, f)
                    if not os.path.islink(fp):
                        total += os.path.getsize(fp)
                except Exception:
                    pass
    except Exception:
        pass
    return total


def trash_size():
    return _size(os.path.expanduser("~/.Trash"))


def trash_empty():
    subprocess.run(["osascript", "-e", 'tell application "Finder" to empty trash'], capture_output=True)


def scan(cat):
    if cat.get("special") == "recycle":
        return recycle_size()
    if cat.get("special") == "trash":
        return trash_size()
    return sum(_size(p) for p in _targets(cat))


def clean(cat):
    """returns (freed_bytes, skipped_count)"""
    if cat.get("special") == "trash":
        before = trash_size()
        trash_empty()
        return max(0, before - trash_size()), 0
    if cat.get("special") == "recycle":
        before = recycle_size()
        recycle_empty()
        return max(0, before - recycle_size()), 0
    freed, skipped = 0, 0
    for p in _targets(cat):
        sz = _size(p)
        try:
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
            freed += sz
        except Exception:
            # partial delete of a folder: count what is really gone
            now = _size(p) if os.path.exists(p) else 0
            freed += max(0, sz - now)
            skipped += 1
    return freed, skipped


def fmt(n):
    n = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024


# ---------- GUI ----------
def run_gui():
    import tkinter as tk
    from tkinter import ttk, messagebox

    cats = categories()
    root = tk.Tk()
    root.title("Mac Cleaner (safe)" if IS_MAC else "PC Cleaner (safe)")
    root.geometry("720x620")
    admin = is_admin()

    top = ttk.Label(root, font=("Segoe UI", 10),
                    text=("Running as Administrator" if admin else
                          "NOT Administrator: Windows Temp / Prefetch / Update cache will be skipped. Use RunCleaner.bat"))
    if IS_MAC:
        top.config(text="Mac: cleans only your own user caches, logs and Trash. No admin needed.")
    top.pack(anchor="w", padx=12, pady=(10, 4))

    frame = ttk.Frame(root)
    frame.pack(fill="x", padx=12)
    vars_, size_lbls = {}, {}
    for i, (name, c) in enumerate(cats.items()):
        v = tk.BooleanVar(value=c["default"])
        vars_[name] = v
        ttk.Checkbutton(frame, text=name, variable=v).grid(row=i, column=0, sticky="w", pady=2)
        s = ttk.Label(frame, text="-", width=12, anchor="e")
        s.grid(row=i, column=1, padx=8)
        size_lbls[name] = s
        ttk.Label(frame, text=c["note"], foreground="#666").grid(row=i, column=2, sticky="w")
    frame.columnconfigure(2, weight=1)

    log = tk.Text(root, height=12, state="disabled", font=("Menlo" if IS_MAC else "Consolas", 10 if IS_MAC else 9))
    log.pack(fill="both", expand=True, padx=12, pady=10)

    def write(msg):
        log.configure(state="normal")
        log.insert("end", msg + "\n")
        log.see("end")
        log.configure(state="disabled")

    btns = ttk.Frame(root)
    btns.pack(fill="x", padx=12, pady=(0, 12))
    b_scan = ttk.Button(btns, text="1. Analyze")
    b_clean = ttk.Button(btns, text="2. Clean selected", state="disabled")
    b_scan.pack(side="left")
    b_clean.pack(side="left", padx=8)

    def set_busy(b):
        for x in (b_scan, b_clean):
            x.configure(state="disabled" if b else "normal")
        if not b and not any(s.cget("text") != "-" for s in size_lbls.values()):
            b_clean.configure(state="disabled")

    def do_scan():
        def work():
            total = 0
            for name, c in cats.items():
                if not vars_[name].get():
                    root.after(0, lambda n=name: size_lbls[n].configure(text="-"))
                    continue
                if c["admin"] and not admin:
                    root.after(0, lambda n=name: size_lbls[n].configure(text="needs admin"))
                    continue
                sz = scan(c)
                total += sz
                root.after(0, lambda n=name, s=sz: size_lbls[n].configure(text=fmt(s)))
            root.after(0, lambda: (write(f"Analyze done. Can free about {fmt(total)}."), set_busy(False),
                                   b_clean.configure(state="normal")))
        set_busy(True)
        write("Analyzing...")
        threading.Thread(target=work, daemon=True).start()

    def do_clean():
        sel = [n for n in cats if vars_[n].get() and not (cats[n]["admin"] and not admin)]
        if not sel:
            messagebox.showinfo("PC Cleaner", "Nothing selected.")
            return
        if not messagebox.askyesno("PC Cleaner", "Delete files from:\n\n- " + "\n- ".join(sel) +
                                   "\n\nPersonal files are never touched. Continue?"):
            return

        def work():
            total = 0
            for n in sel:
                freed, skipped = clean(cats[n])
                total += freed
                root.after(0, lambda n=n, f=freed, s=skipped: write(
                    f"{n}: freed {fmt(f)}" + (f" ({s} items in use, skipped)" if s else "")))
                root.after(0, lambda n=n: size_lbls[n].configure(text="cleaned"))
            root.after(0, lambda: (write(f"DONE. Total freed: {fmt(total)}"), set_busy(False),
                                   b_clean.configure(state="disabled")))
        set_busy(True)
        threading.Thread(target=work, daemon=True).start()

    b_scan.configure(command=do_scan)
    b_clean.configure(command=do_clean)
    write("Tick what you want, press Analyze, then Clean. No registry cleaning, no personal files.")
    root.mainloop()


if __name__ == "__main__":
    if not (IS_WIN or IS_MAC):
        print("Windows or Mac only.")
        sys.exit(1)
    run_gui()
