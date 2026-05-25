"""配置管理：读写 ~/.config/tushare-cli/config.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

from tushare_cli.common.exceptions import TokenMissingError
from tushare_cli.models import AppConfig

CONFIG_DIR = Path.home() / ".config" / "tushare-cli"
CONFIG_FILE = CONFIG_DIR / "config.yaml"


def load() -> AppConfig:
    """加载配置，文件不存在时返回默认配置."""
    if not CONFIG_FILE.exists():
        return AppConfig()
    data = yaml.safe_load(CONFIG_FILE.read_text()) or {}
    return AppConfig.model_validate(data)


def save(config: AppConfig) -> None:
    """写入配置文件."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(yaml.dump(config.model_dump(), allow_unicode=True))


def require_token() -> str:
    """读取 token，未配置时报错."""
    config = load()
    if not config.token:
        raise TokenMissingError(
            "未配置 Tushare token，请先运行：tushare config set-token YOUR_TOKEN"
        )
    return config.token
