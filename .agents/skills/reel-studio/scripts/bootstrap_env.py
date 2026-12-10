#!/usr/bin/env python3
"""Cross-platform environment bootstrapper for Reel Studio (macOS / Linux / Windows)."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

REMOTION_VERSION = "4.0.382"


def extra_bin_dirs() -> list[Path]:
    home = Path.home()
    dirs: list[Path] = []
    system = platform.system()
    if system == "Darwin":
        dirs.extend([Path("/opt/homebrew/bin"), Path("/usr/local/bin")])
    elif system == "Linux":
        dirs.extend([Path("/usr/local/bin"), Path("/usr/bin"), home / ".local/bin"])
    elif system == "Windows":
        local_app = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
        prog = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        dirs.extend([prog / "nodejs", local_app / "Programs/ffmpeg/bin", home / "scoop/shims"])

    nvm_dir = home / ".nvm/versions/node"
    if nvm_dir.is_dir():
        versions = sorted(nvm_dir.iterdir())
        if versions:
            dirs.append(versions[-1] / "bin")
    bun_bin = home / ".bun/bin"
    if bun_bin.is_dir():
        dirs.append(bun_bin)
    return dirs


def find_binary(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    exts = [".exe", ".cmd", ".bat", ""] if platform.system() == "Windows" else [""]
    for d in extra_bin_dirs():
        for ext in exts:
            cand = d / f"{name}{ext}"
            if cand.is_file():
                return str(cand)
    return None


def find_chrome() -> str | None:
    system = platform.system()
    candidates: list[str] = []
    if system == "Darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
    elif system == "Linux":
        candidates = [
            "google-chrome",
            "google-chrome-stable",
            "chromium",
            "chromium-browser",
        ]
    elif system == "Windows":
        pf = os.environ.get("ProgramFiles", "C:/Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")
        la = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))
        candidates = [
            f"{pf}/Google/Chrome/Application/chrome.exe",
            f"{pf86}/Google/Chrome/Application/chrome.exe",
            f"{la}/Google/Chrome/Application/chrome.exe",
        ]
    for c in candidates:
        if os.path.isfile(c):
            return c
        w = shutil.which(c)
        if w:
            return w
    return None


def find_edge_tts_python(venv_dir: Path) -> str | None:
    try:
        subprocess.run(
            [sys.executable, "-c", "import edge_tts"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return sys.executable
    except Exception:
        pass
    py = venv_dir / ("Scripts/python.exe" if platform.system() == "Windows" else "bin/python")
    if py.is_file():
        try:
            subprocess.run(
                [str(py), "-c", "import edge_tts"],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return str(py)
        except Exception:
            pass
    return None


def ensure_edge_tts_venv(venv_dir: Path) -> str:
    existing = find_edge_tts_python(venv_dir)
    if existing:
        return existing
    venv_dir.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)
    py = venv_dir / ("Scripts/python.exe" if platform.system() == "Windows" else "bin/python")
    subprocess.run([str(py), "-m", "pip", "install", "-q", "edge-tts"], check=True)
    return str(py)


def init_project(project_dir: Path, install_deps: bool) -> None:
    (project_dir / "src" / "lib").mkdir(parents=True, exist_ok=True)
    (project_dir / "public" / "audio" / "sfx").mkdir(parents=True, exist_ok=True)
    (project_dir / "public" / "images").mkdir(parents=True, exist_ok=True)
    (project_dir / "out" / "qa").mkdir(parents=True, exist_ok=True)

    pkg = {
        "name": project_dir.name.lower().replace(" ", "-"),
        "version": "1.0.0",
        "private": True,
        "scripts": {
            "build": "remotion bundle",
            "studio": "remotion studio",
            "render": "remotion render src/index.ts MainReel out/reel.mp4",
        },
        "dependencies": {
            "@remotion/captions": REMOTION_VERSION,
            "@remotion/cli": REMOTION_VERSION,
            "@remotion/media": REMOTION_VERSION,
            "@remotion/media-utils": REMOTION_VERSION,
            "@remotion/shapes": REMOTION_VERSION,
            "react": "19.0.0",
            "react-dom": "19.0.0",
            "remotion": REMOTION_VERSION,
        },
        "devDependencies": {
            "@types/react": "19.0.10",
            "@types/react-dom": "19.0.4",
            "typescript": "5.8.2",
        },
    }
    pkg_path = project_dir / "package.json"
    if not pkg_path.exists():
        pkg_path.write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")

    tsconfig = {
        "compilerOptions": {
            "target": "ES2022",
            "module": "commonjs",
            "jsx": "react-jsx",
            "strict": True,
            "esModuleInterop": True,
            "skipLibCheck": True,
            "resolveJsonModule": True,
            "forceConsistentCasingInFileNames": True,
            "outDir": "./dist",
        },
        "include": ["src/**/*"],
    }
    tsc_path = project_dir / "tsconfig.json"
    if not tsc_path.exists():
        tsc_path.write_text(json.dumps(tsconfig, indent=2) + "\n", encoding="utf-8")

    if install_deps:
        npm_bin = find_binary("npm")
        if not npm_bin:
            raise RuntimeError("npm not found on this machine; install Node.js 20+ first.")
        env = os.environ.copy()
        extra = os.pathsep.join(str(d) for d in extra_bin_dirs())
        env["PATH"] = f"{extra}{os.pathsep}{env.get('PATH', '')}"
        subprocess.run([npm_bin, "install"], cwd=str(project_dir), env=env, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap and inspect Reel Studio runtime tools.")
    parser.add_argument("--check", action="store_true", help="Print resolved runtime paths as JSON.")
    parser.add_argument("--venv", default=str(Path.home() / ".cache/reel-studio-venv"), help="Venv path for edge-tts.")
    parser.add_argument("--ensure-tts", action="store_true", help="Install edge-tts into --venv if missing.")
    parser.add_argument("--init-project", type=Path, help="Scaffold a Remotion project directory.")
    parser.add_argument("--install", action="store_true", help="Run npm install when initializing --init-project.")
    args = parser.parse_args()

    venv_dir = Path(args.venv).expanduser()
    tts_py = ensure_edge_tts_venv(venv_dir) if args.ensure_tts else find_edge_tts_python(venv_dir)

    if args.init_project:
        init_project(args.init_project.resolve(), args.install)

    report = {
        "platform": platform.system(),
        "python": sys.executable,
        "edge_tts_python": tts_py,
        "node": find_binary("node"),
        "npm": find_binary("npm"),
        "npx": find_binary("npx"),
        "ffmpeg": find_binary("ffmpeg"),
        "ffprobe": find_binary("ffprobe"),
        "chrome": find_chrome(),
        "higgsfield": find_binary("higgsfield"),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
