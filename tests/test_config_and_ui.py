from pathlib import Path

from open_yt.config import Settings, get_settings, reload_settings
from open_yt.ui import format_duration, format_number


def test_settings_load_and_save(tmp_path: Path, monkeypatch):
    config_file = tmp_path / "config.toml"
    monkeypatch.setattr(Settings, "get_config_path", classmethod(lambda cls: config_file))

    settings = Settings.load()
    assert settings.default_audio_format == "mp3"
    assert settings.default_video_res == "1080"
    assert settings.embed_thumbnail is True

    settings.download_path = tmp_path / "downloads"
    settings.default_audio_format = "flac"
    settings.default_video_res = "720"
    settings.embed_thumbnail = False
    settings.save()

    assert config_file.exists()

    reloaded = reload_settings()
    assert reloaded.download_path == tmp_path / "downloads"
    assert reloaded.default_audio_format == "flac"
    assert reloaded.default_video_res == "720"
    assert reloaded.embed_thumbnail is False
    assert get_settings().default_audio_format == "flac"


def test_ui_formatters():
    assert format_duration(None) == "00:00"
    assert format_duration(65) == "01:05"
    assert format_duration(3661) == "01:01:01"
    assert format_number(None) == "0"
    assert format_number(1234567) == "1,234,567"
