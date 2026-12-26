"""Central Liquid Glass configuration and preset manager for AeroOS 2."""
import json
import os
import signal
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "aeroos"
CONFIG_PATH = CONFIG_DIR / "glass.json"
WALLPAPER_DIR = Path("/usr/share/wallpapers/aeroos")

PRESETS = {
    "Crystal Aurora": {
        "preset": "Crystal Aurora",
        "darkMode": True,
        "wallpaper": str(WALLPAPER_DIR / "crystal-aurora.jpg"),
        "tintColor": "#16223c",
        "accentColor": "#3b82f6",
        "glassOpacity": 0.56,
        "blurRadius": 28,
        "cornerRadius": 18,
        "rimIntensity": 0.72,
        "taskbarFloating": True,
        "taskbarCentered": True,
        "buttonStyle": "ios-pills",
        "showWidgets": True,
        "nightLight": False,
    },
    "Arctic Frost": {
        "preset": "Arctic Frost",
        "darkMode": False,
        "wallpaper": str(WALLPAPER_DIR / "arctic-frost.jpg"),
        "tintColor": "#eef5ff",
        "accentColor": "#0284c7",
        "glassOpacity": 0.62,
        "blurRadius": 32,
        "cornerRadius": 20,
        "rimIntensity": 0.85,
        "taskbarFloating": True,
        "taskbarCentered": True,
        "buttonStyle": "ios-pills",
        "showWidgets": True,
        "nightLight": False,
    },
    "Deep Obsidian": {
        "preset": "Deep Obsidian",
        "darkMode": True,
        "wallpaper": str(WALLPAPER_DIR / "deep-obsidian.jpg"),
        "tintColor": "#0c111d",
        "accentColor": "#6366f1",
        "glassOpacity": 0.68,
        "blurRadius": 24,
        "cornerRadius": 14,
        "rimIntensity": 0.55,
        "taskbarFloating": True,
        "taskbarCentered": True,
        "buttonStyle": "win11-fluent",
        "showWidgets": True,
        "nightLight": False,
    },
    "Rose Quartz": {
        "preset": "Rose Quartz",
        "darkMode": True,
        "wallpaper": str(WALLPAPER_DIR / "rose-quartz.jpg"),
        "tintColor": "#281228",
        "accentColor": "#ec4899",
        "glassOpacity": 0.58,
        "blurRadius": 30,
        "cornerRadius": 22,
        "rimIntensity": 0.78,
        "taskbarFloating": True,
        "taskbarCentered": True,
        "buttonStyle": "ios-pills",
        "showWidgets": True,
        "nightLight": False,
    },
    "Cyber Emerald": {
        "preset": "Cyber Emerald",
        "darkMode": True,
        "wallpaper": str(WALLPAPER_DIR / "cyber-emerald.jpg"),
        "tintColor": "#0b2020",
        "accentColor": "#10b981",
        "glassOpacity": 0.56,
        "blurRadius": 26,
        "cornerRadius": 16,
        "rimIntensity": 0.70,
        "taskbarFloating": True,
        "taskbarCentered": True,
        "buttonStyle": "ios-pills",
        "showWidgets": True,
        "nightLight": False,
    },
    "Golden Horizon": {
        "preset": "Golden Horizon",
        "darkMode": True,
        "wallpaper": str(WALLPAPER_DIR / "golden-horizon.jpg"),
        "tintColor": "#241914",
        "accentColor": "#f59e0b",
        "glassOpacity": 0.58,
        "blurRadius": 28,
        "cornerRadius": 18,
        "rimIntensity": 0.75,
        "taskbarFloating": True,
        "taskbarCentered": True,
        "buttonStyle": "ios-pills",
        "showWidgets": True,
        "nightLight": False,
    },
}

DEFAULT_CONFIG = dict(PRESETS["Crystal Aurora"])


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    try:
        if CONFIG_PATH.exists():
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update(data)
    except Exception:
        pass
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    tmp.replace(CONFIG_PATH)
    notify_shell_reload()


def notify_shell_reload() -> None:
    pid_file = Path("/tmp/aeroos-shell.pid")
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text().strip())
            os.kill(pid, signal.SIGUSR1)
        except Exception:
            pass
