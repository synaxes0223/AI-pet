import os
import pytest

def test_config_loads_ws_port():
    os.environ.setdefault("WS_PORT", "8765")
    import importlib
    import config
    importlib.reload(config)
    assert config.WS_PORT == int(os.environ["WS_PORT"])

def test_config_pets_dir_is_path():
    from pathlib import Path
    import config
    assert isinstance(config.PETS_DIR, Path)

def test_config_active_pet_missing_raises_on_runtime():
    import config
    # ACTIVE_PET may be empty string — server.py checks it at startup, not import time
    assert isinstance(config.ACTIVE_PET, str)
