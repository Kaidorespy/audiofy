# Audiofy

![Version](https://img.shields.io/badge/version-2_in_development-00d4aa)
![Platform](https://img.shields.io/badge/platform-Windows-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Extract audio from video files. Drop a movie, get an mp3.

## Quick Start

**GUI (easiest):**
- Double-click `audiofy` shortcut on desktop
- Drop files or click to browse
- Pick format, hit convert

Output appears next to the original file. Audiofy never overwrites an existing file; if a name is already used, it creates a numbered name such as `movie (1).mp3`.

On first launch, Audiofy looks for FFmpeg in its bundled files, its app-data folder, and the system `PATH`. If it cannot find FFmpeg, the setup dialog can download it or use a folder you select.

## Formats

| format | use case |
|--------|----------|
| mp3 | universal compatibility, good for sharing |
| ogg | better quality per MB, open format |
| flac | lossless archival, audiophile stuff |
| wav | raw uncompressed, editing software |

## Development

Run the tests with:

```powershell
python -m unittest discover -s tests -v
```

Version 2 work is documented in [CHANGELOG.md](CHANGELOG.md). The GUI requires Python with Tkinter during development. Drag and drop additionally uses `windnd`; file browsing still works without it. FFmpeg and FFprobe are required for conversion.
