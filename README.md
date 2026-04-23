# Audiofy

![Status](https://img.shields.io/badge/status-100%25-brightgreen)
![Platform](https://img.shields.io/badge/platform-Windows-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Extract audio from video files. Drop a movie, get an mp3.

## Quick Start

**GUI (easiest):**
- Double-click `audiofy` shortcut on desktop
- Drop files or click to browse
- Pick format, hit convert

**Command line:**
```
audiofy video.mp4              # mp3 at 320kbps
audiofy video.mp4 ogg          # ogg vorbis
audiofy video.mp4 flac         # lossless
audiofy video.mp4 wav          # uncompressed
audiofy video.mp4 all          # all three
```

Output appears next to the original file.

## Formats

| format | use case |
|--------|----------|
| mp3 | universal compatibility, good for sharing |
| ogg | better quality per MB, open format |
| flac | lossless archival, audiophile stuff |
| wav | raw uncompressed, editing software |

## Distributing

Give someone the `audiofy-portable.zip`. They unzip it and either:
- Run `audiofy.exe` directly (portable)
- Run `install.bat` for shortcuts

No dependencies - ffmpeg is bundled.
