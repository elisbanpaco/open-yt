from pathlib import Path
from unittest.mock import MagicMock

from typer.testing import CliRunner

from open_yt.config import Settings
from open_yt.main import app

runner = CliRunner()


def test_cli_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "OPEN-YT" in result.output


def test_cli_config_set_and_show(tmp_path: Path, monkeypatch):
    config_file = tmp_path / "config.toml"
    monkeypatch.setattr(Settings, "get_config_path", classmethod(lambda cls: config_file))

    res_set = runner.invoke(app, ["config", "set", "default_video_res", "720"])
    assert res_set.exit_code == 0
    assert "720" in res_set.output

    res_show = runner.invoke(app, ["config", "show"])
    assert res_show.exit_code == 0
    assert "720p" in res_show.output


def test_cli_audio_download_passes_format(tmp_path: Path, monkeypatch):
    config_file = tmp_path / "config.toml"
    monkeypatch.setattr(Settings, "get_config_path", classmethod(lambda cls: config_file))

    mock_dl = MagicMock(return_value=True)
    monkeypatch.setattr("open_yt.main.MediaDownloader.download_audio", mock_dl)

    result = runner.invoke(
        app,
        ["audio", "download", "https://youtu.be/test", "-f", "flac", "-q", "256"],
    )
    assert result.exit_code == 0
    mock_dl.assert_called_once()
    _, kwargs = mock_dl.call_args
    assert kwargs["quality"] == "256"
    assert kwargs["audio_format"] == "flac"
