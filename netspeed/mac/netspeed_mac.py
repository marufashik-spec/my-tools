"""NetSpeed for Mac - shows internet speed (down/up) in the Mac menu bar (top right).
Click it for options: MB/s or Mbps, Start at login, Quit."""
import os, sys, json, time, plistlib
import psutil
import rumps

CFG = os.path.expanduser("~/Library/Application Support/netspeed_cfg.json")
AGENT = os.path.expanduser("~/Library/LaunchAgents/com.kazimaruf.netspeed.plist")
SKIP = ("lo", "utun", "awdl", "llw", "bridge", "gif", "stf", "anpi", "ap", "vmnet", "vboxnet")


def load_cfg():
    try:
        with open(CFG) as f:
            return json.load(f)
    except Exception:
        return {}


def save_cfg(c):
    try:
        os.makedirs(os.path.dirname(CFG), exist_ok=True)
        with open(CFG, "w") as f:
            json.dump(c, f)
    except Exception:
        pass


def totals():
    rx = tx = 0
    for name, s in psutil.net_io_counters(pernic=True).items():
        if name.lower().startswith(SKIP):
            continue
        rx += s.bytes_recv
        tx += s.bytes_sent
    return rx, tx


def fmt(bps, mode):
    v = bps if mode == "MB" else bps * 8
    unit = "B/s" if mode == "MB" else "bps"
    step = 1024.0 if mode == "MB" else 1000.0
    for p in ("", "K", "M", "G"):
        if v < 1000 or p == "G":
            if p == "":
                return f"{v:.0f} {unit}"
            return f"{v:.1f} {p}{unit}" if v < 100 else f"{v:.0f} {p}{unit}"
        v /= step
    return ""


def set_login(on):
    if on:
        os.makedirs(os.path.dirname(AGENT), exist_ok=True)
        with open(AGENT, "wb") as f:
            plistlib.dump({"Label": "com.kazimaruf.netspeed",
                           "ProgramArguments": [sys.executable, os.path.abspath(__file__)],
                           "RunAtLoad": True}, f)
    else:
        try:
            os.remove(AGENT)
        except FileNotFoundError:
            pass


class NetSpeedApp(rumps.App):
    def __init__(self):
        super().__init__("NetSpeed", title="↓ 0  ↑ 0", quit_button=None)
        self.cfg = load_cfg()
        self.mode = self.cfg.get("mode", "MB")
        self.m_mb = rumps.MenuItem("Show in MB/s (KB/s)", callback=self.use_mb)
        self.m_mbit = rumps.MenuItem("Show in Mbps (Kbps)", callback=self.use_mbit)
        self.m_login = rumps.MenuItem("Start at login", callback=self.toggle_login)
        self.m_login.state = os.path.exists(AGENT)
        self.menu = [self.m_mb, self.m_mbit, None, self.m_login, None,
                     rumps.MenuItem("Quit", callback=lambda _: rumps.quit_application())]
        self.mark()
        self.last_t, self.last = time.time(), totals()
        self.timer = rumps.Timer(self.tick, 1)
        self.timer.start()

    def mark(self):
        self.m_mb.state = self.mode == "MB"
        self.m_mbit.state = self.mode == "Mb"

    def use_mb(self, _):
        self.mode = "MB"; self.cfg["mode"] = "MB"; save_cfg(self.cfg); self.mark()

    def use_mbit(self, _):
        self.mode = "Mb"; self.cfg["mode"] = "Mb"; save_cfg(self.cfg); self.mark()

    def toggle_login(self, item):
        item.state = not item.state
        set_login(bool(item.state))

    def tick(self, _):
        now = time.time()
        rx, tx = totals()
        dt = max(now - self.last_t, 0.001)
        d = max(0, rx - self.last[0]) / dt
        u = max(0, tx - self.last[1]) / dt
        self.last_t, self.last = now, (rx, tx)
        self.title = f"↓ {fmt(d, self.mode)}  ↑ {fmt(u, self.mode)}"


if __name__ == "__main__":
    NetSpeedApp().run()
