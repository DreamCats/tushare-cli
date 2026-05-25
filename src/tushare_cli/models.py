"""共享数据模型."""

from __future__ import annotations

from pydantic import BaseModel


class AppConfig(BaseModel):
    """应用配置."""

    token: str = ""
    api_url: str = "http://api.tushare.pro"
    timeout: int = 30
