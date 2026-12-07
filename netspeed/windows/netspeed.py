"""NetSpeed - small always-on-top internet speed meter that sits on the Windows taskbar.
Drag to move (position is remembered). Right-click for menu."""
import os, sys, json, time, ctypes

try:
    import psutil
except ImportError:
    psutil = None

CFG = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "netspeed_cfg.json")
SKIP = ("loopback", "vethernet", "vmware", "virtualbox", "vbox", "pseudo", "isatap", "teredo", "bluetooth")


def load_cfg():
    try:
        with open(CFG, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_cfg(c):
    try:
        with open(CFG, "w", encoding="utf-8") as f:
            json.dump(c, f)
    except Exception:
        pass


def totals():
    """total (bytes_recv, bytes_sent) over real network adapters"""
    rx = tx = 0
    for name, s in psutil.net_io_counters(pernic=True).items():
        if any(k in name.lower() for k in SKIP):
            continue
        rx += s.bytes_recv
        tx += s.bytes_sent
    return rx, tx


def fmt(bps, mode):
    """bps = bytes per second. mode 'MB' -> KB/s, MB/s ; 'Mb' -> Kbps, Mbps"""
    v = bps if mode == "MB" else bps * 8
    unit = "B/s" if mode == "MB" else "bps"
    for p in ("", "K", "M", "G"):
        if v < 1000 or p == "G":
            if p == "":
                return f"{v:.0f} {unit}"
            return f"{v:.1f} {p}{unit}" if v < 100 else f"{v:.0f} {p}{unit}"
        v /= 1000.0 if mode == "Mb" else 1024.0
    return ""


def startup_path():
    return os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup",
                        "NetSpeed.bat")


def set_autostart(on):
    p = startup_path()
    if on:
        script = os.path.abspath(__file__)
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.exists(pyw):
            pyw = sys.executable
        with open(p, "w", encoding="utf-8") as f:
            f.write(f'@echo off\nstart "" "{pyw}" "{script}"\n')
    else:
        try:
            os.remove(p)
        except Exception:
            pass


def main():
    import tkinter as tk
    if psutil is None:
        import tkinter.messagebox as mb
        mb.showerror("NetSpeed", "psutil missing. Run RunNetSpeed.bat (it installs it).")
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

    cfg = load_cfg()
    mode = cfg.get("mode", "MB")
    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.92)
    BG, FG_D, FG_U = "#101418", "#4CD964", "#FFB020"
    root.configure(bg=BG)
    lbl_d = tk.Label(root, text="↓ 0", bg=BG, fg=FG_D, font=("Segoe UI", 9, "bold"), anchor="w", width=13)
    lbl_u = tk.Label(root, text="↑ 0", bg=BG, fg=FG_U, font=("Segoe UI", 9, "bold"), anchor="w", width=13)
    lbl_d.pack(padx=6, pady=(1, 0))
    lbl_u.pack(padx=6, pady=(0, 1))
    root.update_idletasks()
    w, h = root.winfo_reqwidth(), root.winfo_reqheight()

    if "x" in cfg and "y" in cfg:
        x, y = cfg["x"], cfg["y"]
    else:  # bottom-right, just left of the system tray
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x, y = sw - w - 420, sh - h - 4
    root.geometry(f"{w}x{h}+{x}+{y}")

    drag = {}
    def press(e): drag["x"], drag["y"] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()
    def move(e): root.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}")
    def release(e):
        cfg.update(x=root.winfo_x(), y=root.winfo_y()); save_cfg(cfg)
    for wdg in (root, lbl_d, lbl_u):
        wdg.bind("<ButtonPress-1>", press); wdg.bind("<B1-Motion>", move); wdg.bind("<ButtonRelease-1>", release)

    menu = tk.Menu(root, tearoff=0)
    def set_mode(m):
        nonlocal mode
        mode = m; cfg["mode"] = m; save_cfg(cfg)
    auto = tk.BooleanVar(value=os.path.exists(startup_path()))
    def toggle_auto():
        set_autostart(auto.get()); cfg["auto"] = auto.get(); save_cfg(cfg)
    menu.add_command(label="Show in MB/s (KB/s)", command=lambda: set_mode("MB"))
    menu.add_command(label="Show in Mbps (Kbps)", command=lambda: set_mode("Mb"))
    menu.add_checkbutton(label="Start with Windows", variable=auto, command=toggle_auto)
    menu.add_separator()
    menu.add_command(label="Exit", command=root.destroy)
    def popup(e): menu.tk_popup(e.x_root, e.y_root)
    for wdg in (root, lbl_d, lbl_u):
        wdg.bind("<Button-3>", popup)

    last = {"t": time.time(), "tot": totals()}
    def tick():
        now = time.time()
        rx, tx = totals()
        dt = max(now - last["t"], 0.001)
        d = max(0, rx - last["tot"][0]) / dt
        u = max(0, tx - last["tot"][1]) / dt
        last["t"], last["tot"] = now, (rx, tx)
        lbl_d.config(text="↓ " + fmt(d, mode))
        lbl_u.config(text="↑ " + fmt(u, mode))
        root.attributes("-topmost", True)  # stay above the taskbar
        root.after(1000, tick)
    root.after(1000, tick)
    root.mainloop()


if __name__ == "__main__":
    main()
