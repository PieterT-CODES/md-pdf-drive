#!/bin/bash
# md-pdf-drive installer

set -e

CONFIG_DIR="$HOME/.md-pdf-drive"
SCRIPT_PATH="$CONFIG_DIR/sync.py"
BIN_PATH="/usr/local/bin/md-pdf-drive"

echo "Installing md-pdf-drive..."

# Create config dir and symlink script (symlink = no manual copy needed after updates)
mkdir -p "$CONFIG_DIR"
REAL_SYNC="$(realpath "$(dirname "$0")/sync.py")"
ln -sf "$REAL_SYNC" "$SCRIPT_PATH"
chmod +x "$REAL_SYNC"

# Create global command
sudo tee "$BIN_PATH" > /dev/null << EOF
#!/bin/bash
python3 "$SCRIPT_PATH" "\$@"
EOF
sudo chmod +x "$BIN_PATH"

# Create config file if it doesn't exist yet
if [ ! -f "$CONFIG_DIR/config.ini" ]; then
    cp "$(dirname "$0")/config.example.ini" "$CONFIG_DIR/config.ini"
    echo ""
    echo "Config created at $CONFIG_DIR/config.ini"
    echo "Edit it and set your rclone remote name before using."
else
    echo "Config already exists at $CONFIG_DIR/config.ini — skipping"
fi

echo ""
echo "Done. Usage:"
echo "  cd your-project"
echo "  md-pdf-drive install-hook   # set up auto-sync on git commit"
echo "  md-pdf-drive sync           # manual sync"
