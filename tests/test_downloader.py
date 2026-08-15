#!/usr/bin/env python3

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cli import downloader


class FakeYoutubeDL:
    instances: list["FakeYoutubeDL"] = []

    def __init__(self, options: dict) -> None:
        self.options = options
        self.urls: list[str] = []
        self.instances.append(self)

    def __enter__(self) -> "FakeYoutubeDL":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def download(self, urls: list[str]) -> None:
        self.urls = urls


class DownloaderTests(unittest.TestCase):
    def setUp(self) -> None:
        FakeYoutubeDL.instances.clear()

    def test_accepts_http_and_https_urls(self) -> None:
        self.assertEqual(
            downloader.validate_url("https://example.com/watch?v=1"),
            "https://example.com/watch?v=1",
        )
        self.assertEqual(
            downloader.validate_url("http://example.com/video"),
            "http://example.com/video",
        )

    def test_rejects_local_and_custom_scheme_inputs(self) -> None:
        for value in ("file:///etc/passwd", "javascript:alert(1)", "search words", ""):
            with self.subTest(value=value), self.assertRaises(ValueError):
                downloader.validate_url(value)

    def test_invalid_url_does_not_create_output_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "not-created"
            with self.assertRaises(ValueError):
                downloader.download("file:///tmp/video", output, False, "best")
            self.assertFalse(output.exists())

    @patch.object(downloader.yt_dlp, "YoutubeDL", FakeYoutubeDL)
    def test_best_video_options_and_destination(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "downloads"
            downloader.download("https://example.com/video", output, False, "best")
            instance = FakeYoutubeDL.instances[-1]
            self.assertEqual(instance.urls, ["https://example.com/video"])
            self.assertEqual(instance.options["format"], "bestvideo+bestaudio/best")
            self.assertTrue(str(instance.options["outtmpl"]).startswith(str(output)))

    @patch.object(downloader.yt_dlp, "YoutubeDL", FakeYoutubeDL)
    def test_limited_quality_and_audio_options(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            downloader.download("https://example.com/video", output, False, "720")
            self.assertIn("height<=720", FakeYoutubeDL.instances[-1].options["format"])

            downloader.download("https://example.com/audio", output, True, "best")
            options = FakeYoutubeDL.instances[-1].options
            self.assertEqual(options["format"], "bestaudio/best")
            self.assertEqual(options["postprocessors"][0]["preferredcodec"], "mp3")


if __name__ == "__main__":
    unittest.main()
