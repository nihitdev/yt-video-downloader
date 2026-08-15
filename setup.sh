#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
venv_dir="$project_dir/.venv"
staging_dir="$project_dir/.venv.staging.$$"

cleanup() {
    if [[ -d $staging_dir ]]; then
        find "$staging_dir" -depth -delete
    fi
}
trap cleanup EXIT

if ! command -v python >/dev/null 2>&1; then
    echo "Python is missing. On CachyOS run: sudo pacman -S python" >&2
    exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "FFmpeg is required. Install it with: sudo pacman -S ffmpeg" >&2
    exit 1
fi

python -m venv "$staging_dir"
"$staging_dir/bin/python" -m pip install --requirement "$project_dir/requirements.txt"
if ! "$staging_dir/bin/python" -c 'import tkinter' 2>/dev/null; then
    echo "Tkinter is missing. Install it with: sudo pacman -S tk" >&2
    exit 1
fi

if [[ -e $venv_dir ]]; then
    backup_root=$(mktemp -d "$project_dir/.venv.backup.XXXXXXXX")
    backup_dir="$backup_root/venv"
    mv -- "$venv_dir" "$backup_dir"
fi

if ! mv -- "$staging_dir" "$venv_dir"; then
    if [[ -n ${backup_dir:-} && -d $backup_dir ]]; then
        mv -- "$backup_dir" "$venv_dir"
    fi
    exit 1
fi

if [[ -n ${backup_dir:-} ]]; then
    echo "Previous environment: $backup_dir"
fi
chmod +x "$project_dir/yt-download" "$project_dir/yt-download-gui"

echo
echo "Setup complete."
echo "Terminal: ./yt-download <URL> [URL ...]"
echo "GUI:      ./yt-download-gui"
