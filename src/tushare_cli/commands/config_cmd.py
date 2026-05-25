"""config 子命令实现."""

from __future__ import annotations

import json

import click

from tushare_cli.common.config import CONFIG_FILE, load, save


def show(json_output: bool) -> None:
    """显示当前配置（token 脱敏）."""
    config = load()
    data = config.model_dump()
    if data.get("token"):
        t = data["token"]
        data["token"] = f"{t[:6]}...{t[-4:]}" if len(t) > 12 else "***"
    data["config_file"] = str(CONFIG_FILE)

    if json_output:
        click.echo(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        for k, v in data.items():
            click.echo(f"{k}: {v}")


def set_token(token: str) -> None:
    """写入 Tushare token."""
    config = load()
    config.token = token.strip()
    save(config)
    click.echo(f"✓ token 已保存到 {CONFIG_FILE}")
