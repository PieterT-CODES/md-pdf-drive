

## What this tool does

`md-pdf-drive` converts git-tracked Markdown files in a project to PDF and uploads them to a Google Drive folder named after the project. It runs automatically on every `git commit` via a post-commit hook.

# md-pdf-drive

![md-pdf-drive](image.png)

## Main capabilities

- Converts only git-tracked `.md` files — ignores `node_modules`, generated files, and anything not explicitly added to the repository
- Uploads PDFs to Google Drive under `MD-Docs/{project-name}/`, keeping projects organized in one place
- Preserves subdirectory structure of the source project inside the Drive folder
- Supports two rendering backends: CSS (via Chromium headless) and LaTeX (via xelatex/pdflatex)
- Theme system — multiple CSS stylesheets, switchable via config
- Detects project name automatically from git remote URL or directory name
- Single global installation, works across any number of projects

## Typical use cases

- Keeping PDF documentation in sync with a codebase without manual export steps
- Archiving `README.md`, architecture notes, and decision logs as readable PDFs after each commit
- Sharing project documentation with people who don't use Markdown editors
- Maintaining a structured Drive folder of all project docs across a development environment

## Support

If this project helped you:

[![Support](https://img.shields.io/badge/☕_buy_me_coffee-support-black?style=for-the-badge)](https://ko-fi.com/pietertcodes)

## Installation

**Requirements:** Python 3.8+, `pandoc`, `rclone`, Chromium (for CSS renderer) or a LaTeX engine (for LaTeX renderer)

```bash
# 1. Clone the repository
git clone https://github.com/your-username/md-pdf-drive
cd md-pdf-drive

# 2. Run the installer
chmod +x install.sh
./install.sh
```

The installer:
- Symlinks `sync.py` to `~/.md-pdf-drive/sync.py`
- Symlinks the `themes/` folder to `~/.md-pdf-drive/themes/`
- Creates a wrapper command at `~/.local/bin/md-pdf-drive`
- Copies `config.example.ini` to `~/.md-pdf-drive/config.ini` if not already present

Make sure `~/.local/bin` is in your `PATH`:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

**Configure rclone for Google Drive:**

```bash
rclone config
# Follow the prompts: New remote → name it "gdrive" → Google Drive → default options → browser auth
```

**Edit the config file:**

```bash
nano ~/.md-pdf-drive/config.ini
```

Set `rclone_remote` to the name you gave your rclone remote (e.g. `gdrive`).

## Quick start

```bash
# Go to any git project with .md files
cd ~/projects/my-project

# Install the git hook (also runs the first sync immediately)
md-pdf-drive install-hook

# From now on, every commit triggers a sync automatically.
# To sync manually at any time:
md-pdf-drive sync
```

## Configuration

Config file location: `~/.md-pdf-drive/config.ini`

```ini
[drive]
# Name of your rclone remote (check available remotes: rclone listremotes)
rclone_remote = gdrive

# Root folder on Google Drive — project subfolders are created inside it
drive_folder = MD-Docs

[pdf]
# Rendering backend: "css" or "latex"
# css   — pandoc → HTML + CSS theme → Chromium headless → PDF
# latex — pandoc → xelatex/pdflatex → PDF
renderer = css

# CSS theme name — filename from themes/ folder without the .css extension
theme = default
```

**Available themes** (in `themes/`):

| Theme | Description |
|---|---|
| `default` | Compact, technical, monospace code blocks |
| `warm-editorial` | Serif fonts, warm parchment tones, drop caps |

To add a new theme, place a `.css` file in `~/projects/md-pdf-drive/themes/` and set its name in `config.ini`.

## Output

PDFs are uploaded to Google Drive at:

```
MD-Docs/
  {project-name}/
    README.pdf
    docs/
      architecture.pdf
      api-notes.pdf
```

The folder name matches the git remote repository name, or falls back to the local directory name if no remote is set. Subdirectory structure from the source project is preserved.

The tool prints a summary to stdout after each run:

```
[md-pdf-drive] Project:  my-project
[md-pdf-drive] Renderer: css
[md-pdf-drive] Found 4 .md file(s)
  ✓ README.md
  ✓ docs/architecture.md
  ✓ docs/api-notes.md
  ✓ reading_for_me/decisions.md
[md-pdf-drive] Uploading to gdrive:MD-Docs/my-project ...
[md-pdf-drive] Done — 4 file(s) synced
```

## Limitations

- Only converts files tracked by git (`git ls-files`). Untracked or `.gitignore`d files are skipped.
- CSS renderer requires Chromium or Google Chrome installed and accessible in `PATH`. If not found, falls back to plain pandoc PDF output without styling.
- LaTeX renderer requires `texlive-xetex` or equivalent. LaTeX conversion is slower than CSS for large files.
- Google Fonts in CSS themes (e.g. `warm-editorial`) require an internet connection during conversion, as Chromium fetches them at render time.
- The tool does not delete PDFs from Drive when `.md` files are removed from the project. Cleanup must be done manually.
- Runs synchronously in the post-commit hook — large projects with many `.md` files will add a few seconds to commit time.

## Troubleshooting

**`md-pdf-drive: command not found`**
Make sure `~/.local/bin` is in your `PATH`. Add `export PATH="$HOME/.local/bin:$PATH"` to `~/.bashrc` and restart the terminal.

**`Config not found`**
Run `./install.sh` from the project directory, or manually copy `config.example.ini` to `~/.md-pdf-drive/config.ini`.

**`rclone upload failed`**
Run `rclone lsd gdrive:` to verify the remote is correctly configured. Re-run `rclone config` if needed.

**`No tracked .md files found`**
Files must be added to git first: `git add your-file.md`. The tool only converts files visible to `git ls-files`.

**CSS theme not applied / PDF looks unstyled**
Check that Chromium is installed (`which chromium-browser` or `which chromium`). The tool falls back to unstyled pandoc output if Chromium is not found.

**`pandoc` conversion failed for a specific file**
Run `pandoc your-file.md -o /tmp/test.pdf` manually to see the error. Common causes: unsupported Markdown extensions, missing LaTeX packages (LaTeX renderer), or corrupted file encoding.

## License

MIT

## Author

Built as a personal automation tool for syncing project documentation to Google Drive. Designed to stay out of the way — configure once, forget about it.
