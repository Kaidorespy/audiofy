# Changelog

All notable Audiofy changes are recorded here.

## Version 2 - in development

### Added

- A visible `2.0-dev` version marker in the window title during development.
- A conversion button that becomes a cancel control while work is running.
- Detailed error messages identifying failed files and FFmpeg's final error.
- Automated regression tests for output naming, duration display, and FFmpeg commands.

### Changed

- Output names are now non-destructive. Existing files are preserved and new files use numbered names such as `song (1).mp3`.
- Same-format conversions no longer target the source file.
- Remaining time is formatted correctly and estimated from actual conversion speed.
- The bitrate selector is disabled for OGG, FLAC, and WAV, where it does not apply.
- Configuration files use UTF-8 and atomic replacement to reduce corruption risk.
- FFmpeg download errors are clearer when an upstream archive has an unexpected layout.

### Fixed

- Fixed minute values being incorrectly labeled as seconds in the countdown.
- Failed and canceled conversions now remove incomplete output files.

### Planned

- Output-folder selection and an option to open it after conversion.
- A richer file queue with per-file controls and results.
- Remembered conversion preferences.
- Optional metadata and cover-art preservation.
- A decision on supported command-line behavior and portable FFmpeg packaging.
