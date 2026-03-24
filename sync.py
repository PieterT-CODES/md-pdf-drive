
#!/usr/bin/env python3
"""
md-pdf-drive: Convert git-tracked .md files to PDF and sync to Google Drive.

Commands:
  sync           - convert all tracked .md files and upload to Drive
  install-hook   - install git post-commit hook in current project
"""

import sys
import subprocess
import shutil
import configparser
from pathlib import Path

CONFIG_DIR  = Path.home() / ".md-pdf-drive"
CONFIG_FILE = CONFIG_DIR / "config.ini"
THEMES_DIR  = CONFIG_DIR / "themes"
LATEX_FILE  = CONFIG_DIR / "latex.yml"
# Snap chromium cannot write to /tmp — use home-based temp dir
WORK_DIR = Path.home() / "md-pdf-drive-work"


def load_config():
    if not CONFIG_FILE.exists():
        print(f"[md-pdf-drive] Config not found at {CONFIG_FILE}")
        print(f"[md-pdf-drive] Run install.sh first, then edit {CONFIG_FILE}")
        sys.exit(1)

    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)

    try:
        return {
            "rclone_remote": config["drive"]["rclone_remote"],
            "drive_folder":  config["drive"]["drive_folder"],
            "renderer":      config.get("pdf", "renderer", fallback="css"),
            "theme":         config.get("pdf", "theme", fallback="default"),
        }
    except KeyError as e:
        print(f"[md-pdf-drive] Missing config key: {e}")
        sys.exit(1)


def get_project_name():
    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True, text=True, check=True
        )
        url = result.stdout.strip().rstrip("/")
        name = url.split("/")[-1]
        if name.endswith(".git"):
            name = name[:-4]
        if name:
            return name
    except subprocess.CalledProcessError:
        pass
    return Path.cwd().name


def get_tracked_md_files():
    try:
        result = subprocess.run(
            ["git", "ls-files"],
            capture_output=True, text=True, check=True
        )
        return [f for f in result.stdout.strip().splitlines() if f.endswith(".md")]
    except subprocess.CalledProcessError:
        print("[md-pdf-drive] Error: not inside a git repository")
        sys.exit(1)


def check_dependencies(renderer):
    missing = []
    for tool in ["pandoc", "rclone"]:
        if subprocess.run(["which", tool], capture_output=True).returncode != 0:
            missing.append(tool)
    if renderer == "latex":
        for engine in ["xelatex", "pdflatex"]:
            if subprocess.run(["which", engine], capture_output=True).returncode == 0:
                break
        else:
            missing.append("xelatex or pdflatex (install texlive-xetex)")
    if missing:
        print(f"[md-pdf-drive] Missing tools: {', '.join(missing)}")
        sys.exit(1)


def find_chromium():
    for name in ["chromium-browser", "chromium", "google-chrome", "google-chrome-stable"]:
        result = subprocess.run(["which", name], capture_output=True, text=True)
        if result.returncode == 0:
            return result.stdout.strip()
    return None


def find_latex_engine():
    for engine in ["xelatex", "pdflatex"]:
        if subprocess.run(["which", engine], capture_output=True).returncode == 0:
            return engine
    return None


def convert_css(md_file, output_dir, theme="default"):
    """Render via pandoc → HTML + CSS → Chromium → PDF"""
    md_path  = Path(md_file)
    pdf_path = output_dir / md_path.with_suffix(".pdf")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    html_path = output_dir / md_path.with_suffix(".html")

    pandoc_cmd = [
        "pandoc", str(Path.cwd() / md_file),
        "-o", str(html_path),
        "--standalone",
    ]
    css_file = THEMES_DIR / f"{theme}.css"
    if css_file.exists():
        pandoc_cmd += ["--css", str(css_file)]
    else:
        print(f"[md-pdf-drive] Warning: theme '{theme}' not found at {css_file}")

    subprocess.run(pandoc_cmd, check=True, capture_output=True)

    chromium = find_chromium()
    if chromium:
        subprocess.run(
            [chromium, "--headless", "--no-sandbox", "--disable-gpu",
             f"--print-to-pdf={pdf_path}", str(html_path)],
            check=True, capture_output=True
        )
    else:
        # Fallback: pandoc direct (no CSS applied)
        subprocess.run(
            ["pandoc", str(Path.cwd() / md_file), "-o", str(pdf_path)],
            check=True, capture_output=True
        )

    html_path.unlink(missing_ok=True)
    return pdf_path


def convert_latex(md_file, output_dir):
    """Render via pandoc → PDF using LaTeX engine"""
    md_path  = Path(md_file)
    pdf_path = output_dir / md_path.with_suffix(".pdf")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    engine = find_latex_engine()

    pandoc_cmd = [
        "pandoc", str(Path.cwd() / md_file),
        "-o", str(pdf_path),
        f"--pdf-engine={engine}",
    ]
    if LATEX_FILE.exists():
        pandoc_cmd += ["--metadata-file", str(LATEX_FILE)]

    subprocess.run(pandoc_cmd, check=True, capture_output=True)
    return pdf_path


def convert_to_pdf(md_file, output_dir, renderer, theme="default"):
    if renderer == "latex":
        return convert_latex(md_file, output_dir)
    return convert_css(md_file, output_dir, theme)


def cmd_sync():
    config       = load_config()
    renderer     = config["renderer"]
    project_name = get_project_name()
    md_files     = get_tracked_md_files()

    check_dependencies(renderer)

    if not md_files:
        print("[md-pdf-drive] No tracked .md files found — nothing to do")
        return

    print(f"[md-pdf-drive] Project:  {project_name}")
    print(f"[md-pdf-drive] Renderer: {renderer}")
    print(f"[md-pdf-drive] Found {len(md_files)} .md file(s)")

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    WORK_DIR.mkdir(parents=True)

    try:
        ok, failed = [], []

        for md_file in md_files:
            try:
                convert_to_pdf(md_file, WORK_DIR, renderer, config["theme"])
                print(f"  ✓ {md_file}")
                ok.append(md_file)
            except subprocess.CalledProcessError:
                print(f"  ✗ {md_file} (conversion failed)")
                failed.append(md_file)

        if not ok:
            print("[md-pdf-drive] No files converted successfully")
            return

        remote = f"{config['rclone_remote']}:{config['drive_folder']}/{project_name}"
        print(f"[md-pdf-drive] Uploading to {remote} ...")

        result = subprocess.run(
            ["rclone", "copy", str(WORK_DIR), remote, "--include", "*.pdf"]
        )
        if result.returncode == 0:
            print(f"[md-pdf-drive] Done — {len(ok)} file(s) synced")
        else:
            print("[md-pdf-drive] rclone upload failed")
            sys.exit(1)

        if failed:
            print(f"[md-pdf-drive] Warning: {len(failed)} file(s) failed: {failed}")

    finally:
        shutil.rmtree(WORK_DIR, ignore_errors=True)


def cmd_install_hook():
    git_dir = Path(".git")
    if not git_dir.exists():
        print("[md-pdf-drive] Error: not a git repository (no .git directory found)")
        sys.exit(1)

    hook_path   = git_dir / "hooks" / "post-commit"
    script_path = CONFIG_DIR / "sync.py"

    hook_content = f"""#!/bin/bash
# md-pdf-drive: auto-sync .md files to Google Drive on commit
python3 "{script_path}" sync
"""

    if hook_path.exists():
        print(f"[md-pdf-drive] post-commit hook already exists at {hook_path}")
        answer = input("Overwrite? [y/N] ").strip().lower()
        if answer != "y":
            print("Aborted")
            return

    hook_path.write_text(hook_content)
    hook_path.chmod(0o755)
    print(f"[md-pdf-drive] Hook installed at {hook_path}")
    print("[md-pdf-drive] Every git commit will now trigger a sync")
    print("[md-pdf-drive] Running initial sync...")
    cmd_sync()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]

    if command == "sync":
        cmd_sync()
    elif command == "install-hook":
        cmd_install_hook()
    else:
        print(f"[md-pdf-drive] Unknown command: {command}")
        print("Available commands: sync, install-hook")
        sys.exit(1)
