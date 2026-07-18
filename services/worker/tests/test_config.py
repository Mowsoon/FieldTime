import os
from importlib import reload
from src import config


def test_config_default_mapping():
    os.environ.pop("DB_HOST", None)
    reload(config)
    assert config.Config.DB_HOST == "localhost"
    assert config.Config.HEALTH_HOST == "0.0.0.0"
