#!/usr/bin/env python3
"""Tkinter GUI for the yt-dlp downloader."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import yt_dlp

from cli.downloader import download, validate_url


class QueueLogger:
    def __init__(self, events: queue.Queue) -> None:
        self.events = events

    def debug(self, message: str) -> None:
        if not message.startswith("[debug]"):
            self.events.put(("log", message))

    info = debug

    def warning(self, message: str) -> None:
        self.events.put(("log", f"Warning: {message}"))

    def error(self, message: str) -> None:
        self.events.put(("log", f"Error: {message}"))


class DownloaderGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Video Downloader")
        self.geometry("760x620")
        self.minsize(620, 500)
        self.events: queue.Queue = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.output = tk.StringVar(value=str(Path.home() / "Downloads" / "YouTube"))
        self.quality = tk.StringVar(value="best")
        self.audio = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Ready")
        self._build()
        self.after(100, self._poll_events)

    def _build(self) -> None:
        root = ttk.Frame(self, padding=16)
        root.pack(fill="both", expand=True)
        ttk.Label(root, text="Video or playlist URLs (one per line)").pack(anchor="w")
        self.urls = tk.Text(root, height=9, wrap="word")
        self.urls.pack(fill="x", pady=(5, 12))

        folder = ttk.Frame(root)
        folder.pack(fill="x", pady=(0, 10))
        ttk.Label(folder, text="Save to:").pack(side="left")
        ttk.Entry(folder, textvariable=self.output).pack(
            side="left", fill="x", expand=True, padx=8
        )
        ttk.Button(folder, text="Browse", command=self._browse).pack(side="right")

        options = ttk.Frame(root)
        options.pack(fill="x", pady=(0, 12))
        ttk.Label(options, text="Quality:").pack(side="left")
        ttk.Combobox(
            options,
            textvariable=self.quality,
            state="readonly",
            width=10,
            values=("best", "2160", "1440", "1080", "720", "480", "360"),
        ).pack(side="left", padx=(8, 20))
        ttk.Checkbutton(options, text="Audio only (MP3)", variable=self.audio).pack(
            side="left"
        )

        buttons = ttk.Frame(root)
        buttons.pack(fill="x", pady=(0, 10))
        self.start_button = ttk.Button(
            buttons, text="Download All", command=self._start
        )
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(
            buttons, text="Stop", command=self._stop, state="disabled"
        )
        self.stop_button.pack(side="left", padx=8)
        ttk.Label(buttons, textvariable=self.status).pack(side="right")

        self.progress = ttk.Progressbar(root, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 10))
        self.log = tk.Text(root, height=12, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)

    def _browse(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.output.get())
        if selected:
            self.output.set(selected)

    def _start(self) -> None:
        urls = [
            line.strip()
            for line in self.urls.get("1.0", "end").splitlines()
            if line.strip()
        ]
        if not urls:
            messagebox.showwarning("No URLs", "Enter at least one URL.")
            return
        invalid = []
        for url in urls:
            try:
                validate_url(url)
            except ValueError as error:
                invalid.append(str(error))
        if invalid:
            messagebox.showerror("Invalid URL", "\n".join(invalid))
            return

        self.cancel_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.progress.configure(value=0)
        self.status.set(f"Starting {len(urls)} download(s)...")
        settings = (
            Path(self.output.get()).expanduser(),
            self.audio.get(),
            self.quality.get(),
        )
        self.worker = threading.Thread(
            target=self._download_all, args=(urls, *settings), daemon=True
        )
        self.worker.start()

    def _stop(self) -> None:
        self.cancel_event.set()
        self.status.set("Stopping...")

    def _hook(self, data: dict) -> None:
        if self.cancel_event.is_set():
            raise yt_dlp.utils.DownloadCancelled("Stopped by user")
        if data.get("status") == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            downloaded = data.get("downloaded_bytes", 0)
            if total:
                self.events.put(("progress", downloaded * 100 / total))
        elif data.get("status") == "finished":
            self.events.put(("progress", 100))
            self.events.put(("log", "Download complete; processing..."))

    def _download_all(
        self, urls: list[str], output: Path, audio_only: bool, quality: str
    ) -> None:
        failed = 0
        logger = QueueLogger(self.events)
        for index, url in enumerate(urls, 1):
            if self.cancel_event.is_set():
                break
            self.events.put(("status", f"Downloading {index} of {len(urls)}"))
            self.events.put(("log", f"\n[{index}/{len(urls)}] {url}"))
            self.events.put(("progress", 0))
            try:
                download(url, output, audio_only, quality, self._hook, logger)
            except (yt_dlp.utils.DownloadError, yt_dlp.utils.DownloadCancelled) as error:
                if self.cancel_event.is_set():
                    break
                failed += 1
                self.events.put(("log", f"Failed: {error}"))
            except (OSError, ValueError) as error:
                failed += 1
                self.events.put(("log", f"Failed: {error}"))
        completed = "Stopped" if self.cancel_event.is_set() else f"Finished ({failed} failed)"
        self.events.put(("done", completed))

    def _poll_events(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.log.configure(state="normal")
                    self.log.insert("end", str(value) + "\n")
                    self.log.see("end")
                    self.log.configure(state="disabled")
                elif kind == "progress":
                    self.progress.configure(value=float(value))
                elif kind == "status":
                    self.status.set(str(value))
                elif kind == "done":
                    self.status.set(str(value))
                    self.start_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
        except queue.Empty:
            pass
        self.after(100, self._poll_events)


if __name__ == "__main__":
    DownloaderGUI().mainloop()
