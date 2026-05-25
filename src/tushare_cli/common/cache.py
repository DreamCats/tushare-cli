"""本地 SQLite 短期缓存层（KV）。

设计要点：
- 缓存键 = sha256(api_name + 排序后的 params)
- TTL 按 api_name 分档（TTL_BY_API），未命中表则用 DEFAULT_TTL
- TUSHARE_CLI_NO_CACHE=1 全局禁用，便于 --no-cache 选项注入
- 长期层（按行落地、可永久缓存的历史数据）在 history.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

CACHE_DB = Path.home() / ".config" / "tushare-cli" / "cache.db"
DEFAULT_TTL = 86_400  # 24h

# 接口 TTL 分档（秒）。准静态接口给长 TTL，当日盘中接口给短 TTL。
# 历史区间型接口（daily / fina_indicator 等）走长期层 history.py，
# 仍保留 24h 短期 TTL 作为「网络回包整体快照」的兜底。
TTL_BY_API: dict[str, int] = {
    # 准静态：列表 / 公司信息 / 日历，变化以天/周为单位
    "stock_basic": 7 * 86_400,
    "stock_company": 7 * 86_400,
    "fut_basic": 7 * 86_400,
    "cb_basic": 7 * 86_400,
    "fund_basic": 7 * 86_400,
    "index_basic": 7 * 86_400,
    "fund_manager": 7 * 86_400,
    "trade_cal": 30 * 86_400,
    # 概念板块成员变动慢
    "dc_index": 7 * 86_400,
    "ths_index": 7 * 86_400,
    "dc_member": 24 * 3_600,
    "ths_member": 24 * 3_600,
    # 当日盘中接口：盘中可能反复刷新，给短 TTL
    "top_list": 3_600,
    "top_inst": 3_600,
    "limit_list_d": 3_600,
    "limit_step": 3_600,
    "limit_strongest": 3_600,
    "ths_hot": 1_800,
    "dc_hot": 1_800,
}


def ttl_for(api_name: str) -> int:
    return TTL_BY_API.get(api_name, DEFAULT_TTL)


def disabled() -> bool:
    return os.environ.get("TUSHARE_CLI_NO_CACHE") == "1"


def _key(api_name: str, params: dict[str, Any]) -> str:
    raw = json.dumps(
        {"api": api_name, "p": params},
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def _conn() -> sqlite3.Connection:
    CACHE_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(CACHE_DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cache (
            key        TEXT PRIMARY KEY,
            api_name   TEXT NOT NULL,
            fetched_at INTEGER NOT NULL,
            data       TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_api ON cache(api_name)")
    return conn


def get(
    api_name: str, params: dict[str, Any], ttl: int = DEFAULT_TTL
) -> list[dict[str, Any]] | None:
    """命中返回 list[dict]，未命中或过期返回 None."""
    if disabled() or ttl <= 0:
        return None
    k = _key(api_name, params)
    with _conn() as c:
        row = c.execute(
            "SELECT fetched_at, data FROM cache WHERE key=?", (k,)
        ).fetchone()
    if not row:
        return None
    fetched_at, data = row
    if (time.time() - fetched_at) > ttl:
        return None
    result: list[dict[str, Any]] = json.loads(data)
    return result


def put(api_name: str, params: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    if disabled():
        return
    k = _key(api_name, params)
    payload = json.dumps(rows, ensure_ascii=False, default=str)
    with _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO cache (key, api_name, fetched_at, data)"
            " VALUES (?, ?, ?, ?)",
            (k, api_name, int(time.time()), payload),
        )


def stats() -> dict[str, Any]:
    """每个 api_name 的条数、总字节、最后命中时间."""
    with _conn() as c:
        rows = c.execute(
            "SELECT api_name, COUNT(*), SUM(LENGTH(data)), MAX(fetched_at)"
            " FROM cache GROUP BY api_name ORDER BY COUNT(*) DESC"
        ).fetchall()
        total = c.execute("SELECT COUNT(*), SUM(LENGTH(data)) FROM cache").fetchone()
    return {
        "db_path": str(CACHE_DB),
        "total_entries": total[0] or 0,
        "total_bytes": total[1] or 0,
        "by_api": [
            {
                "api_name": r[0],
                "count": r[1],
                "bytes": r[2],
                "last_fetched_ts": r[3],
            }
            for r in rows
        ],
    }


def clear(api_name: str | None = None) -> int:
    """清空缓存，返回被删除的条数."""
    with _conn() as c:
        if api_name:
            cur = c.execute("DELETE FROM cache WHERE api_name=?", (api_name,))
        else:
            cur = c.execute("DELETE FROM cache")
        return cur.rowcount
