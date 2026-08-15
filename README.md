# YouTube Video Downloader

A small Python CLI and Tkinter GUI powered by `yt-dlp`. Only download content
you have permission to save, and follow the platform's terms and local law.

## Structure

```text
cli/                 command-line implementation
gui/                 Tkinter interface
tests/               isolated unit tests
yt-download          CLI launcher
yt-download-gui      GUI launcher
setup.sh             local virtual-environment setup
requirements.txt     pinned Python dependencies
```

The generated `.venv`, Python caches, partial downloads, and old environment
backups are excluded from Git.

## Setup on Arch Linux or CachyOS

Install system dependencies:

```sh
sudo pacman -S --needed python ffmpeg tk
```

Then clone and set up the project:

```sh
git clone https://github.com/nihitdev/yt-video-downloader.git
cd yt-video-downloader
./setup.sh
```

Setup builds a new virtual environment in a staging directory. An existing
`.venv` is moved to a uniquely named `.venv.backup.*` directory only after the
new environment and Tkinter have been validated. If setup fails before the
swap, the existing environment is untouched.

## Usage

```sh
# Interactive URL prompt
./yt-download

# Best available video and audio quality
./yt-download 'https://www.youtube.com/watch?v=...'

# Multiple videos
./yt-download 'URL_1' 'URL_2' 'URL_3'

# URLs listed one per line; blank lines and comments are ignored
./yt-download --file urls.txt

# Video up to 720p
./yt-download --quality 720 'URL'

# Extract 192k MP3 audio
./yt-download --audio 'URL'

# Choose an output folder
./yt-download --output "$HOME/Videos" 'URL'

# Open the graphical interface
./yt-download-gui
```

The default output folder is `~/Downloads/YouTube`. Playlist URLs work too.
Only explicit HTTP and HTTPS URLs are accepted; local file and custom-scheme
inputs fail before an output directory is created.

## Development

Use the project environment after setup:

```sh
.venv/bin/python -m compileall -q cli gui tests
.venv/bin/python -m unittest discover -s tests -v
bash -n setup.sh yt-download yt-download-gui
shellcheck setup.sh yt-download yt-download-gui
git diff --check
```

Tests use temporary output directories and mocked `yt-dlp` downloads. They do
not contact YouTube or write to the real download folder. GitHub Actions runs
the same syntax and behavior checks.

## License

MIT
