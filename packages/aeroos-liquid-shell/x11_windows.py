"""Live X11 EWMH window tracker for Windows 7 Superbar."""
import subprocess


def list_open_windows() -> list[dict]:
    """Return list of open X11 windows: [{'id': hex_id, 'title': str, 'class': str}]."""
    try:
        out = subprocess.check_output(["wmctrl", "-lx"], text=True, stderr=subprocess.DEVNULL)
    except Exception:
        return []
    wins = []
    for line in out.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 5:
            continue
        wid, desk, wclass, _host, title = parts
        if desk == "-1":  # Skip sticky desktop/dock/panel windows
            continue
        if any(skip in wclass.lower() for skip in ("aeroos-shell", "shell_main.py")):
            continue
        wins.append({"id": wid, "class": wclass.split(".")[0].lower(), "title": title})
    return wins


def activate_window(wid: str) -> None:
    subprocess.Popen(["wmctrl", "-ia", wid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def close_window(wid: str) -> None:
    subprocess.Popen(["wmctrl", "-ic", wid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def maximize_window(wid: str) -> None:
    subprocess.Popen(["wmctrl", "-ir", wid, "-b", "toggle,maximized_vert,maximized_horz"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def show_desktop() -> None:
    subprocess.Popen(["wmctrl", "-k", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
