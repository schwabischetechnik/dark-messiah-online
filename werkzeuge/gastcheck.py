"""Passive Linux-Bestandsaufnahme. Auch mit ssh HOST python3 -B - < ... nutzbar."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess


def graphics():
    if not shutil.which("lspci"):
        return None
    result = subprocess.run(["lspci", "-nn"], env=dict(os.environ, LC_ALL="C"),
                            capture_output=True, text=True, timeout=10)
    if result.returncode:
        return None
    return [line for line in result.stdout.splitlines()
            if any(key in line for key in ("VGA compatible", "3D controller", "Display controller"))]


def drm_devices(root=Path("/sys/class/drm"), dev=Path("/dev/dri")):
    devices = {}
    for node in sorted(root.glob("*")):
        if not (node.name.startswith(("card", "renderD")) and "-" not in node.name):
            continue
        driver = node / "device/driver"
        outputs = {}
        for status in root.glob(node.name + "-*/status"):
            outputs[status.parent.name] = status.read_text().strip()
        devices[node.name] = {
            "treiber": driver.resolve().name if driver.exists() else None,
            "zugriff_rw": os.access(dev / node.name, os.R_OK | os.W_OK),
            "ausgaenge": outputs,
        }
    return devices


def inspect(home):
    steam = home / ".steam/debian-installation"
    apps = steam / "steamapps"
    game = apps / "common/Dark Messiah Might and Magic Single Player"
    files = {
        "Steam-Pfad": steam,
        "Proton Experimental": apps / "common/Proton - Experimental/proton",
        "Profil 2100": apps / "compatdata/2100/pfx/drive_c",
        "Spiel": game / "mm.exe",
        "Advanced SDK": game / "_mods/advanced_sdk/info.json",
        "Co-op": game / "_mods/dm_coop/info.json",
    }
    return {
        "architektur": platform.machine(),
        "frei_home_GiB": shutil.disk_usage(home).free // 2**30,
        "grafik": graphics(),
        "drm": drm_devices(),
        "nvidia_geraete_rw": {p.name: os.access(p, os.R_OK | os.W_OK)
                              for p in (Path("/dev/nvidiactl"), Path("/dev/nvidia0"))
                              if p.exists()},
        "weitere_steam_pfade": {name: (home / name).is_dir() for name in
                                (".local/share/Steam", ".steam/steam",
                                 ".var/app/com.valvesoftware.Steam/data/Steam", "snap/steam")},
        "display_in_dieser_sitzung": bool(os.getenv("DISPLAY")),
        "X_sockets": len(list(Path("/tmp/.X11-unix").glob("X*"))),
        "werkzeuge": {tool: bool(shutil.which(tool)) for tool in
                       "steam Xorg Xvfb gamescope xauth xdotool vulkaninfo vkcube bwrap".split()},
        "vulkan_loader_debian": {abi: (Path("/usr/lib") / abi / "libvulkan.so.1").is_file()
                                 for abi in ("i386-linux-gnu", "x86_64-linux-gnu")},
        "launcher_standardpfade": {name: path.exists() for name, path in files.items()},
        "spielbereitschaft": "ungeprüft",
    }


if __name__ == "__main__":
    print(json.dumps(inspect(Path.home()), ensure_ascii=False, indent=2))
