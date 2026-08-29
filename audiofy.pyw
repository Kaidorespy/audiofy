"""
audiofy - drag & drop audio extraction
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import threading
import os
import sys
import re
import json
import shutil
import zipfile
import urllib.request
import time
from pathlib import Path

FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
APP_VERSION = "2.0-dev"

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)

def get_app_data_dir():
    """Get persistent app data directory"""
    app_data = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'audiofy')
    os.makedirs(app_data, exist_ok=True)
    return app_data

def get_config_path():
    return os.path.join(get_app_data_dir(), 'config.json')

def load_config():
    try:
        with open(get_config_path(), 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}

def save_config(config):
    config_path = get_config_path()
    temp_path = config_path + '.tmp'
    with open(temp_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)
    os.replace(temp_path, config_path)

def get_output_path(input_path, fmt):
    """Return a non-destructive output path next to the input file."""
    input_path = Path(input_path)
    candidate = input_path.with_suffix(f".{fmt}")
    if candidate != input_path and not candidate.exists():
        return candidate

    counter = 1
    while True:
        candidate = input_path.with_name(f"{input_path.stem} ({counter}).{fmt}")
        if not candidate.exists():
            return candidate
        counter += 1

def format_duration(seconds):
    """Format a duration for a compact UI countdown."""
    if seconds is None or seconds < 0:
        return "--"
    seconds = int(round(seconds))
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    if minutes:
        return f"{minutes}m {seconds:02d}s"
    return f"{seconds}s"

def build_ffmpeg_args(ffmpeg, input_path, output_path, fmt, bitrate):
    """Build the FFmpeg command for a conversion."""
    args = [ffmpeg, "-i", str(input_path), "-vn"]
    if fmt == "mp3":
        args += ["-acodec", "libmp3lame", "-b:a", f"{bitrate}k"]
    elif fmt == "ogg":
        args += ["-acodec", "libvorbis", "-q:a", "8"]
    elif fmt == "flac":
        args += ["-acodec", "flac", "-compression_level", "8"]
    elif fmt == "wav":
        args += ["-acodec", "pcm_s24le"]
    else:
        raise ValueError(f"unsupported format: {fmt}")
    return args + ["-map_metadata", "-1", "-n", str(output_path)]

def find_ffmpeg():
    """Find ffmpeg, returns (ffmpeg_path, ffprobe_path) or (None, None)"""
    config = load_config()

    # 1. Check saved config path
    if config.get('ffmpeg_dir'):
        ffmpeg = os.path.join(config['ffmpeg_dir'], 'ffmpeg.exe')
        ffprobe = os.path.join(config['ffmpeg_dir'], 'ffprobe.exe')
        if os.path.exists(ffmpeg) and os.path.exists(ffprobe):
            return ffmpeg, ffprobe

    # 2. Check bundled (in _internal/ffmpeg for pyinstaller)
    bundled_ffmpeg = resource_path(os.path.join("ffmpeg", "ffmpeg.exe"))
    bundled_ffprobe = resource_path(os.path.join("ffmpeg", "ffprobe.exe"))
    if os.path.exists(bundled_ffmpeg) and os.path.exists(bundled_ffprobe):
        return bundled_ffmpeg, bundled_ffprobe

    # 3. Check app data directory (downloaded)
    app_ffmpeg_dir = os.path.join(get_app_data_dir(), 'ffmpeg')
    ffmpeg = os.path.join(app_ffmpeg_dir, 'ffmpeg.exe')
    ffprobe = os.path.join(app_ffmpeg_dir, 'ffprobe.exe')
    if os.path.exists(ffmpeg) and os.path.exists(ffprobe):
        return ffmpeg, ffprobe

    # 4. Check system PATH
    ffmpeg_in_path = shutil.which('ffmpeg')
    ffprobe_in_path = shutil.which('ffprobe')
    if ffmpeg_in_path and ffprobe_in_path:
        return ffmpeg_in_path, ffprobe_in_path

    return None, None


class FFmpegSetupDialog:
    def __init__(self, parent):
        self.result = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("ffmpeg required")
        self.dialog.geometry("400x280")
        self.dialog.configure(bg="#1a1a2e")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        # center on parent
        self.dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 200
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 140
        self.dialog.geometry(f"400x280+{x}+{y}")

        # header
        tk.Label(
            self.dialog,
            text="ffmpeg not found",
            bg="#1a1a2e",
            fg="#00d4aa",
            font=('Segoe UI', 16, 'bold')
        ).pack(pady=(25, 10))

        tk.Label(
            self.dialog,
            text="audiofy needs ffmpeg to convert files.\nchoose an option below:",
            bg="#1a1a2e",
            fg="#888",
            font=('Segoe UI', 10),
            justify="center"
        ).pack(pady=(0, 20))

        # buttons
        btn_frame = tk.Frame(self.dialog, bg="#1a1a2e")
        btn_frame.pack(pady=10)

        self.download_btn = tk.Button(
            btn_frame,
            text="download ffmpeg (~80MB)",
            command=self.download,
            bg="#00d4aa",
            fg="white",
            font=('Segoe UI', 11, 'bold'),
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
            width=25
        )
        self.download_btn.pack(pady=5)

        tk.Button(
            btn_frame,
            text="browse for ffmpeg folder",
            command=self.browse,
            bg="#0f3460",
            fg="white",
            font=('Segoe UI', 10),
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            width=25
        ).pack(pady=5)

        tk.Button(
            btn_frame,
            text="cancel",
            command=self.cancel,
            bg="#333",
            fg="#888",
            font=('Segoe UI', 10),
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            width=25
        ).pack(pady=5)

        # progress
        self.progress_label = tk.Label(
            self.dialog,
            text="",
            bg="#1a1a2e",
            fg="#888",
            font=('Segoe UI', 9)
        )
        self.progress_label.pack(pady=(10, 0))

        self.dialog.protocol("WM_DELETE_WINDOW", self.cancel)

    def download(self):
        self.download_btn.config(state="disabled", bg="#555", text="downloading...")
        self.progress_label.config(text="this may take a minute...")
        threading.Thread(target=self._download_thread, daemon=True).start()

    def _download_thread(self):
        try:
            app_dir = get_app_data_dir()
            zip_path = os.path.join(app_dir, 'ffmpeg.zip')
            ffmpeg_dir = os.path.join(app_dir, 'ffmpeg')

            # download
            self.dialog.after(0, lambda: self.progress_label.config(text="downloading ffmpeg..."))
            urllib.request.urlretrieve(FFMPEG_URL, zip_path)

            # extract
            self.dialog.after(0, lambda: self.progress_label.config(text="extracting..."))
            with zipfile.ZipFile(zip_path, 'r') as zf:
                # find the bin folder inside the zip
                bin_folder = None
                for name in zf.namelist():
                    if name.endswith('/bin/ffmpeg.exe'):
                        bin_folder = name.rsplit('ffmpeg.exe', 1)[0]
                        break

                if not bin_folder:
                    raise RuntimeError("download did not contain ffmpeg binaries")

                os.makedirs(ffmpeg_dir, exist_ok=True)

                # extract just the binaries
                for filename in ['ffmpeg.exe', 'ffprobe.exe']:
                    source = bin_folder + filename
                    with zf.open(source) as src, open(os.path.join(ffmpeg_dir, filename), 'wb') as dst:
                        dst.write(src.read())

            # cleanup zip
            os.remove(zip_path)

            self.result = (os.path.join(ffmpeg_dir, 'ffmpeg.exe'), os.path.join(ffmpeg_dir, 'ffprobe.exe'))
            self.dialog.after(0, self.dialog.destroy)

        except Exception as e:
            self.dialog.after(0, lambda: self._download_error(str(e)))

    def _download_error(self, error):
        self.download_btn.config(state="normal", bg="#00d4aa", text="download ffmpeg (~80MB)")
        self.progress_label.config(text=f"error: {error[:50]}", fg="#ff6b6b")

    def browse(self):
        folder = filedialog.askdirectory(title="select folder containing ffmpeg.exe")
        if folder:
            ffmpeg = os.path.join(folder, 'ffmpeg.exe')
            ffprobe = os.path.join(folder, 'ffprobe.exe')

            if os.path.exists(ffmpeg) and os.path.exists(ffprobe):
                # save to config
                config = load_config()
                config['ffmpeg_dir'] = folder
                save_config(config)

                self.result = (ffmpeg, ffprobe)
                self.dialog.destroy()
            else:
                self.progress_label.config(text="ffmpeg.exe and ffprobe.exe not found in that folder", fg="#ff6b6b")

    def cancel(self):
        self.result = None
        self.dialog.destroy()

    def show(self):
        self.dialog.wait_window()
        return self.result


class AudiofyApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"audiofy {APP_VERSION}")
        self.root.geometry("420x380")
        self.root.configure(bg="#1a1a2e")
        self.root.resizable(False, False)

        # center on screen
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - 210
        y = (self.root.winfo_screenheight() // 2) - 190
        self.root.geometry(f"420x380+{x}+{y}")

        self.files = []
        self.ffmpeg = None
        self.ffprobe = None
        self.cancel_flag = False
        self.process = None

        # styling
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TCombobox", padding=5, font=('Segoe UI', 10))
        style.configure("pink.Horizontal.TProgressbar",
                        troughcolor='#16213e',
                        background='#00d4aa',
                        lightcolor='#00d4aa',
                        darkcolor='#00d4aa',
                        bordercolor='#0f3460',
                        thickness=8)

        # header
        header = tk.Label(
            root,
            text="audiofy",
            bg="#1a1a2e",
            fg="#00d4aa",
            font=('Segoe UI', 20, 'bold')
        )
        header.pack(pady=(15, 5))

        subtitle = tk.Label(
            root,
            text="video to audio, zero friction",
            bg="#1a1a2e",
            fg="#555",
            font=('Segoe UI', 9)
        )
        subtitle.pack()

        # drop zone
        self.drop_frame = tk.Frame(root, bg="#16213e", highlightbackground="#0f3460", highlightthickness=2)
        self.drop_frame.pack(pady=15, padx=25, fill="both", expand=True)

        self.drop_label = tk.Label(
            self.drop_frame,
            text="drop files here\nor click to browse",
            bg="#16213e",
            fg="#666",
            font=('Segoe UI', 12),
            cursor="hand2"
        )
        self.drop_label.pack(expand=True, fill="both", pady=30)
        self.drop_label.bind("<Button-1>", self.select_files)
        self.drop_frame.bind("<Button-1>", self.select_files)

        # progress section
        progress_frame = tk.Frame(root, bg="#1a1a2e")
        progress_frame.pack(pady=(0, 5), padx=25, fill="x")

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            style="pink.Horizontal.TProgressbar",
            length=370
        )
        self.progress_bar.pack(fill="x")

        self.progress_label = tk.Label(
            progress_frame,
            text="",
            bg="#1a1a2e",
            fg="#888",
            font=('Segoe UI', 9)
        )
        self.progress_label.pack(pady=(3, 0))

        # controls frame
        controls = tk.Frame(root, bg="#1a1a2e")
        controls.pack(pady=10, padx=25, fill="x")

        # format selector
        format_frame = tk.Frame(controls, bg="#1a1a2e")
        format_frame.pack(side="left")

        tk.Label(format_frame, text="format", bg="#1a1a2e", fg="#555", font=('Segoe UI', 9)).pack(anchor="w")
        self.format_var = tk.StringVar(value="mp3")
        self.format_combo = ttk.Combobox(
            format_frame,
            textvariable=self.format_var,
            values=["mp3", "ogg", "flac", "wav"],
            state="readonly",
            width=8
        )
        self.format_combo.pack()
        self.format_combo.bind("<<ComboboxSelected>>", self.on_format_changed)

        # quality selector
        quality_frame = tk.Frame(controls, bg="#1a1a2e")
        quality_frame.pack(side="left", padx=(15, 0))

        tk.Label(quality_frame, text="quality", bg="#1a1a2e", fg="#555", font=('Segoe UI', 9)).pack(anchor="w")
        self.quality_var = tk.StringVar(value="320 kbps")
        self.quality_combo = ttk.Combobox(
            quality_frame,
            textvariable=self.quality_var,
            values=["128 kbps", "192 kbps", "256 kbps", "320 kbps"],
            state="readonly",
            width=10
        )
        self.quality_combo.pack()

        # convert button
        self.convert_btn = tk.Button(
            controls,
            text="convert",
            command=self.convert,
            bg="#00d4aa",
            fg="white",
            font=('Segoe UI', 11, 'bold'),
            relief="flat",
            padx=25,
            pady=5,
            cursor="hand2",
            activebackground="#00b894",
            activeforeground="white"
        )
        self.convert_btn.pack(side="right", pady=(10, 0))

        # status
        self.status = tk.Label(
            root,
            text="",
            bg="#1a1a2e",
            fg="#555",
            font=('Segoe UI', 9)
        )
        self.status.pack(pady=(5, 15))

        # enable windows drag-drop
        self.setup_drag_drop()

        # check for ffmpeg after window is shown
        self.root.after(100, self.check_ffmpeg)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def check_ffmpeg(self):
        """Check for ffmpeg on startup"""
        self.ffmpeg, self.ffprobe = find_ffmpeg()

        if not self.ffmpeg:
            dialog = FFmpegSetupDialog(self.root)
            result = dialog.show()

            if result:
                self.ffmpeg, self.ffprobe = result
                self.status.config(text="ffmpeg ready", fg="#00d4aa")
            else:
                self.status.config(text="ffmpeg required - click to setup", fg="#ff6b6b")
                self.status.bind("<Button-1>", lambda e: self.check_ffmpeg())
                self.status.config(cursor="hand2")

    def setup_drag_drop(self):
        try:
            import windnd
            windnd.hook_dropfiles(self.root, self.on_drop)
        except ImportError:
            pass

    def on_drop(self, files):
        self.files = [f.decode() if isinstance(f, bytes) else f for f in files]
        self.update_file_display()

    def select_files(self, event=None):
        files = filedialog.askopenfilenames(
            title="select files to convert",
            filetypes=[
                ("Video files", "*.mp4 *.mkv *.avi *.mov *.webm *.flv *.wmv *.m4v"),
                ("Audio files", "*.wav *.flac *.ogg *.m4a *.aac *.wma"),
                ("All files", "*.*")
            ]
        )
        if files:
            self.files = list(files)
            self.update_file_display()

    def update_file_display(self):
        if len(self.files) == 1:
            name = Path(self.files[0]).stem
            if len(name) > 35:
                name = name[:32] + "..."
            self.drop_label.config(text=name, fg="#00d4aa")
        elif len(self.files) > 1:
            self.drop_label.config(text=f"{len(self.files)} files ready", fg="#00d4aa")

    def get_duration(self, filepath):
        """Get duration of media file in seconds using ffprobe"""
        try:
            args = [
                self.ffprobe,
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(filepath)
            ]
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return float(result.stdout.strip())
        except:
            return 0

    def parse_time(self, time_str):
        """Parse ffmpeg time string (HH:MM:SS.ms) to seconds"""
        try:
            parts = time_str.split(':')
            hours = float(parts[0])
            minutes = float(parts[1])
            seconds = float(parts[2])
            return hours * 3600 + minutes * 60 + seconds
        except:
            return 0

    def format_time(self, seconds):
        return format_duration(seconds)

    def on_format_changed(self, event=None):
        """Bitrate only applies to MP3 output."""
        if self.format_var.get() == "mp3":
            self.quality_combo.config(state="readonly")
        else:
            self.quality_combo.config(state="disabled")

    def cancel_conversion(self):
        self.cancel_flag = True
        self.convert_btn.config(state="disabled", text="canceling...", bg="#555")
        self.status.config(text="canceling after current operation...", fg="#ffb347")
        process = self.process
        if process and process.poll() is None:
            process.terminate()

    def close(self):
        self.cancel_flag = True
        process = self.process
        if process and process.poll() is None:
            process.terminate()
        self.root.destroy()

    def convert(self):
        if not self.ffmpeg:
            self.check_ffmpeg()
            return

        if not self.files:
            self.status.config(text="no files selected", fg="#00d4aa")
            return

        self.cancel_flag = False
        fmt = self.format_var.get()
        bitrate = self.quality_var.get().split()[0]
        files = list(self.files)
        self.convert_btn.config(text="cancel", command=self.cancel_conversion, bg="#ff6b6b")
        self.progress_var.set(0)
        threading.Thread(target=self._convert_thread, args=(files, fmt, bitrate), daemon=True).start()

    def _convert_thread(self, files, fmt, bitrate):
        total_files = len(files)
        done = 0
        errors = 0
        failures = []

        for file_idx, filepath in enumerate(files):
            if self.cancel_flag:
                break

            name = Path(filepath).stem
            short_name = name[:22] + "..." if len(name) > 25 else name

            # get duration for progress calculation
            duration = self.get_duration(filepath)

            self.root.after(0, lambda n=short_name, i=file_idx, t=total_files:
                self.status.config(text=f"[{i+1}/{t}] {n}", fg="#888"))

            input_path = Path(filepath)
            output_path = get_output_path(input_path, fmt)
            args = build_ffmpeg_args(self.ffmpeg, input_path, output_path, fmt, bitrate)

            try:
                started_at = time.monotonic()
                self.process = subprocess.Popen(
                    args,
                    stderr=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    universal_newlines=True,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )

                # read stderr for progress
                time_pattern = re.compile(r'time=(\d+:\d+:\d+\.\d+)')

                error_tail = []
                for line in self.process.stderr:
                    error_tail.append(line.strip())
                    error_tail = error_tail[-8:]
                    if self.cancel_flag:
                        self.process.terminate()
                        break

                    match = time_pattern.search(line)
                    if match and duration > 0:
                        current_time = self.parse_time(match.group(1))
                        file_progress = min((current_time / duration) * 100, 100)

                        # overall progress: completed files + current file progress
                        overall = ((file_idx + file_progress / 100) / total_files) * 100

                        elapsed = time.monotonic() - started_at
                        speed = current_time / max(elapsed, 0.1)
                        remaining = (duration - current_time) / max(speed, 0.01)
                        remaining_str = self.format_time(remaining) if current_time > 0.5 else "calculating..."

                        self.root.after(0, lambda p=overall, r=remaining_str:
                            self._update_progress(p, r))

                self.process.wait()

                if self.process.returncode == 0:
                    done += 1
                elif not self.cancel_flag:
                    output_path.unlink(missing_ok=True)
                    failures.append(f"{input_path.name}: {error_tail[-1] if error_tail else 'conversion failed'}")
                    errors += 1
                else:
                    output_path.unlink(missing_ok=True)

            except Exception as e:
                errors += 1
                failures.append(f"{input_path.name}: {e}")
            finally:
                self.process = None

        self.root.after(0, self._convert_done, done, errors, failures, self.cancel_flag)

    def _update_progress(self, percent, remaining):
        self.progress_var.set(percent)
        self.progress_label.config(text=f"{percent:.0f}% - {remaining} remaining")

    def _convert_done(self, done, errors, failures, canceled):
        self.convert_btn.config(state="normal", text="convert", command=self.convert, bg="#00d4aa")
        self.progress_var.set(100 if errors == 0 and not canceled else 0)
        self.progress_label.config(text="")

        if canceled:
            self.status.config(text=f"canceled - {done} file{'s' if done != 1 else ''} converted", fg="#ffb347")
        elif errors == 0:
            self.status.config(text=f"done - {done} file{'s' if done != 1 else ''} converted", fg="#00d9a0")
        else:
            self.status.config(text=f"{done} converted, {errors} failed", fg="#ffb347")
            messagebox.showerror("conversion errors", "\n\n".join(failures))

        self.files = []
        self.drop_label.config(text="drop files here\nor click to browse", fg="#666")

if __name__ == "__main__":
    root = tk.Tk()

    try:
        icon_path = resource_path("icon.ico")
        if os.path.exists(icon_path):
            root.iconbitmap(icon_path)
    except:
        pass

    app = AudiofyApp(root)
    root.mainloop()
