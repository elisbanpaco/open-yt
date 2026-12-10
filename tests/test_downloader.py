from pathlib import Path
from unittest.mock import MagicMock

import yt_dlp

from open_yt.config import Settings
from open_yt.downloader import MediaDownloader, _clean_error
from open_yt.updater import is_403_error, is_bot_check_error


def _make_downloader(tmp_path: Path, monkeypatch) -> MediaDownloader:
    config_file = tmp_path / "config.toml"
    monkeypatch.setattr(Settings, "get_config_path", classmethod(lambda cls: config_file))
    downloader = MediaDownloader()
    downloader.settings.download_path = tmp_path / "out"
    return downloader


def test_clean_error_strips_ansi():
    err = Exception("\x1b[0;31mERROR:\x1b[0m F_MJhtjxLss: Sign in to confirm you're not a bot.")
    assert _clean_error(err) == "ERROR: F_MJhtjxLss: Sign in to confirm you're not a bot."


def test_error_detectors():
    assert is_403_error(Exception("HTTP Error 403: Forbidden")) is True
    assert is_403_error(Exception("Sign in to confirm you're not a bot")) is False
    assert is_bot_check_error(Exception("Sign in to confirm you're not a bot")) is True
    assert is_bot_check_error(Exception("Sign in to confirm you’re not a bot")) is True
    assert is_bot_check_error(Exception("HTTP Error 403: Forbidden")) is False


def test_download_video_skip_info_avoids_duplicate_extraction(tmp_path: Path, monkeypatch):
    downloader = _make_downloader(tmp_path, monkeypatch)
    extract_mock = MagicMock(return_value={"title": "Demo"})
    monkeypatch.setattr(downloader, "_extract_info", extract_mock)

    captured_opts = []

    class FakeYDL:
        def __init__(self, opts):
            captured_opts.append(opts)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def download(self, urls):
            assert urls == ["https://youtu.be/dQw4w9WgXcQ"]

    monkeypatch.setattr(yt_dlp, "YoutubeDL", FakeYDL)

    ok = downloader.download_video("https://youtu.be/dQw4w9WgXcQ", quality="720", skip_info=True)
    assert ok is True
    extract_mock.assert_not_called()
    assert captured_opts[0]["format"] == "bestvideo[height<=720]+bestaudio/best"


def test_download_audio_custom_format_restores_setting(tmp_path: Path, monkeypatch):
    downloader = _make_downloader(tmp_path, monkeypatch)
    downloader.settings.default_audio_format = "mp3"
    extract_mock = MagicMock(return_value={"title": "Song"})
    monkeypatch.setattr(downloader, "_extract_info", extract_mock)

    captured_opts = []

    class FakeYDL:
        def __init__(self, opts):
            captured_opts.append(opts)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def download(self, urls):
            pass

    monkeypatch.setattr(yt_dlp, "YoutubeDL", FakeYDL)

    ok = downloader.download_audio(
        "https://youtu.be/dQw4w9WgXcQ",
        quality="192",
        audio_format="flac",
        skip_info=True,
    )
    assert ok is True
    extract_mock.assert_not_called()
    assert captured_opts[0]["postprocessors"][0]["preferredcodec"] == "flac"
    assert captured_opts[0]["postprocessors"][0]["preferredquality"] == "192"
    assert downloader.settings.default_audio_format == "mp3"


def test_download_video_handles_bot_error_cleanly(tmp_path: Path, monkeypatch):
    downloader = _make_downloader(tmp_path, monkeypatch)

    class FailingYDL:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def download(self, urls):
            raise yt_dlp.utils.DownloadError(
                "\x1b[0;31mERROR:\x1b[0m Sign in to confirm you're not a bot."
            )

    monkeypatch.setattr(yt_dlp, "YoutubeDL", FailingYDL)

    ok = downloader.download_video("https://youtu.be/dQw4w9WgXcQ", skip_info=True)
    assert ok is False
