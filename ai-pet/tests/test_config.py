import os
import importlib
import pytest


def test_config_ws_port_default(monkeypatch):
    monkeypatch.delenv("WS_PORT", raising=False)
    import config
    importlib.reload(config)
    assert config.WS_PORT == 8765


def test_config_pets_dir_is_path():
    from pathlib import Path
    import config
    assert isinstance(config.PETS_DIR, Path)


def test_config_active_pet_is_str():
    import config
    assert isinstance(config.ACTIVE_PET, str)
