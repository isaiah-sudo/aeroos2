"""Dynamic /usr/share/applications/*.desktop scanner for Start -> All Programs & Search."""
import configparser
from pathlib import Path


def scan_applications() -> list[dict]:
    apps = []
    seen = set()
    for d in [Path("/usr/share/applications"), Path.home() / ".local/share/applications"]:
        if not d.exists():
            continue
        for f in sorted(d.glob("*.desktop")):
            cp = configparser.ConfigParser(interpolation=None)
            try:
                cp.read(f, encoding="utf-8")
                if "Desktop Entry" not in cp:
                    continue
                sec = cp["Desktop Entry"]
                if sec.get("NoDisplay", "").lower() == "true" or sec.get("Hidden", "").lower() == "true":
                    continue
                name = sec.get("Name", "").strip()
                exec_cmd = sec.get("Exec", "").strip()
                if not name or not exec_cmd or name in seen:
                    continue
                seen.add(name)
                # Strip %u %U %f %F field codes
                clean_cmd = [tok for tok in exec_cmd.split() if not tok.startswith("%")]
                apps.append({
                    "name": name,
                    "comment": sec.get("Comment", "").strip(),
                    "icon": sec.get("Icon", "application-x-executable").strip(),
                    "cmd": clean_cmd,
                })
            except Exception:
                continue
    return apps
