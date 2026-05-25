"""长期缓存层：按行落地历史数据，支持区间补全。

设计要点
========
- 适用于「时间序列 + 历史不可变」的接口（日线、月度宏观、财务报告期等）
- 主键 (api_name, ts_code, date_key)；date_key = 行内时间字段
  （trade_date / end_date / month / quarter / date）
- 区间请求时按本地已有数据算缺失段，只补缺失，再合并返回
- 当日及未来数据（date_key >= today）永不入库，避免「盘中快照」污染历史
- 共用同一个 cache.db 文件，独立 history 表

简化假设
========
- 一次性缓存的"已覆盖区间"被假定为**连续**（即本地 [min, max] 之间不留洞）
  这意味着用户必须按区间请求；不支持「跳着请求」后正确算缺失
- 这个假设覆盖了 99% 量化研究的请求模式：从某起点持续推到最新
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from dataclasses import dataclass
from typing import Any

from tushare_cli.common import cache as _cache


@dataclass(frozen=True)
class HistorySpec:
    """长期层接口规约。"""

    api_name: str
    date_field: str  # 行内时间字段名（trade_date / end_date / month / quarter / date）
    date_kind: str  # day | month | quarter
    ts_code_field: str | None = "ts_code"  # 行内 ts_code 字段；None 表示全市场
    req_start_param: str = "start_date"
    req_end_param: str = "end_date"
    req_ts_code_param: str | None = "ts_code"


# 接入长期层的接口白名单。其余接口走 cache.py 短期 KV。
SPECS: dict[str, HistorySpec] = {
    # ----- bar 行情（day） -----
    "daily": HistorySpec("daily", "trade_date", "day"),
    "weekly": HistorySpec("weekly", "trade_date", "day"),
    "monthly": HistorySpec("monthly", "trade_date", "day"),
    "daily_basic": HistorySpec("daily_basic", "trade_date", "day"),
    "adj_factor": HistorySpec("adj_factor", "trade_date", "day"),
    # ----- 指数（day） -----
    "index_daily": HistorySpec("index_daily", "trade_date", "day"),
    "index_weekly": HistorySpec("index_weekly", "trade_date", "day"),
    "index_monthly": HistorySpec("index_monthly", "trade_date", "day"),
    "index_dailybasic": HistorySpec("index_dailybasic", "trade_date", "day"),
    "sw_daily": HistorySpec("sw_daily", "trade_date", "day"),
    "ci_daily": HistorySpec("ci_daily", "trade_date", "day"),
    "index_global": HistorySpec("index_global", "trade_date", "day"),
    # ----- 期货 / 可转债 / 基金（day） -----
    "fut_daily": HistorySpec("fut_daily", "trade_date", "day"),
    "cb_daily": HistorySpec("cb_daily", "trade_date", "day"),
    "fund_nav": HistorySpec("fund_nav", "end_date", "day"),
    # ----- 财务报告期（day，按公告 end_date） -----
    "income": HistorySpec("income", "end_date", "day", req_start_param="start_date"),
    "balancesheet": HistorySpec("balancesheet", "end_date", "day"),
    "cashflow": HistorySpec("cashflow", "end_date", "day"),
    "fina_indicator": HistorySpec("fina_indicator", "end_date", "day"),
    # ----- 利率 / 美债（day，全市场，无 ts_code） -----
    "shibor": HistorySpec(
        "shibor", "date", "day", ts_code_field=None, req_ts_code_param=None
    ),
    "lpr_data": HistorySpec(
        "lpr_data", "date", "day", ts_code_field=None, req_ts_code_param=None
    ),
    "libor": HistorySpec("libor", "date", "day"),  # libor 有 curr_type 维度
    "hibor": HistorySpec(
        "hibor", "date", "day", ts_code_field=None, req_ts_code_param=None
    ),
    "us_tycr": HistorySpec(
        "us_tycr", "date", "day", ts_code_field=None, req_ts_code_param=None
    ),
    "us_trycr": HistorySpec(
        "us_trycr", "date", "day", ts_code_field=None, req_ts_code_param=None
    ),
    "us_tltr": HistorySpec(
        "us_tltr", "date", "day", ts_code_field=None, req_ts_code_param=None
    ),
    # ----- 宏观月频（month） -----
    "cn_cpi": HistorySpec(
        "cn_cpi",
        "month",
        "month",
        ts_code_field=None,
        req_start_param="start_m",
        req_end_param="end_m",
        req_ts_code_param=None,
    ),
    "cn_ppi": HistorySpec(
        "cn_ppi",
        "month",
        "month",
        ts_code_field=None,
        req_start_param="start_m",
        req_end_param="end_m",
        req_ts_code_param=None,
    ),
    "cn_m": HistorySpec(
        "cn_m",
        "month",
        "month",
        ts_code_field=None,
        req_start_param="start_m",
        req_end_param="end_m",
        req_ts_code_param=None,
    ),
    "sf_month": HistorySpec(
        "sf_month",
        "month",
        "month",
        ts_code_field=None,
        req_start_param="start_m",
        req_end_param="end_m",
        req_ts_code_param=None,
    ),
    "cn_pmi": HistorySpec(
        "cn_pmi",
        "month",
        "month",
        ts_code_field=None,
        req_start_param="start_m",
        req_end_param="end_m",
        req_ts_code_param=None,
    ),
    # ----- 宏观季频（quarter） -----
    "cn_gdp": HistorySpec(
        "cn_gdp",
        "quarter",
        "quarter",
        ts_code_field=None,
        req_start_param="start_q",
        req_end_param="end_q",
        req_ts_code_param=None,
    ),
}


def is_managed(api_name: str) -> bool:
    return api_name in SPECS


def spec_for(api_name: str) -> HistorySpec | None:
    return SPECS.get(api_name)


# ----- 时间工具 -----


def _today_date() -> dt.date:
    """单独抽出来便于测试 monkeypatch."""
    return dt.date.today()


def today_key(kind: str) -> str:
    """当前周期对应的 date_key。盘中查询用它判断「>= 今天」要不要落库。"""
    today = _today_date()
    if kind == "day":
        return today.strftime("%Y%m%d")
    if kind == "month":
        return today.strftime("%Y%m")
    if kind == "quarter":
        q = (today.month - 1) // 3 + 1
        return f"{today.year}Q{q}"
    raise ValueError(f"unknown date_kind: {kind}")


def prev_key(kind: str, key: str) -> str:
    """date_key 减一个周期。用于计算"截止昨天"的右端点。"""
    if kind == "day":
        d = dt.datetime.strptime(key, "%Y%m%d").date() - dt.timedelta(days=1)
        return d.strftime("%Y%m%d")
    if kind == "month":
        y, m = int(key[:4]), int(key[4:])
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        return f"{y:04d}{m:02d}"
    if kind == "quarter":
        y, q = int(key[:4]), int(key[-1])
        q -= 1
        if q == 0:
            y, q = y - 1, 4
        return f"{y}Q{q}"
    raise ValueError(f"unknown date_kind: {kind}")


# ----- DB 层 -----


def _conn() -> sqlite3.Connection:
    _cache.CACHE_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_cache.CACHE_DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS history (
            api_name   TEXT NOT NULL,
            ts_code    TEXT NOT NULL DEFAULT '',
            date_key   TEXT NOT NULL,
            data       TEXT NOT NULL,
            PRIMARY KEY (api_name, ts_code, date_key)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_hist_lookup"
        " ON history(api_name, ts_code, date_key)"
    )
    return conn


def put_rows(
    spec: HistorySpec,
    rows: list[dict[str, Any]],
    ts_code_override: str | None = None,
) -> int:
    """按行落地。date_key >= today 的行会被丢弃。返回实际入库行数。"""
    if _cache.disabled() or not rows:
        return 0

    cutoff = today_key(spec.date_kind)
    records: list[tuple[str, str, str, str]] = []
    for row in rows:
        dk = row.get(spec.date_field)
        if dk is None:
            continue
        dk = str(dk)
        if dk >= cutoff:
            continue
        if spec.ts_code_field is None:
            tc = ts_code_override or ""
        else:
            tc = str(row.get(spec.ts_code_field) or ts_code_override or "")
        records.append(
            (spec.api_name, tc, dk, json.dumps(row, ensure_ascii=False, default=str))
        )

    if not records:
        return 0

    with _conn() as c:
        c.executemany(
            "INSERT OR REPLACE INTO history (api_name, ts_code, date_key, data)"
            " VALUES (?, ?, ?, ?)",
            records,
        )
    return len(records)


def query(
    spec: HistorySpec,
    ts_code: str | None,
    start: str | None,
    end: str | None,
) -> list[dict[str, Any]]:
    """按区间从本地读出。ts_code=None / "" 表示全市场维度。"""
    sql = "SELECT data FROM history WHERE api_name=?"
    args: list[Any] = [spec.api_name]
    if spec.ts_code_field is not None:
        sql += " AND ts_code=?"
        args.append(ts_code or "")
    if start:
        sql += " AND date_key>=?"
        args.append(start)
    if end:
        sql += " AND date_key<=?"
        args.append(end)
    sql += " ORDER BY date_key DESC"
    with _conn() as c:
        rows = c.execute(sql, args).fetchall()
    return [json.loads(r[0]) for r in rows]


def coverage(spec: HistorySpec, ts_code: str | None) -> tuple[str | None, str | None]:
    """返回本地已有数据的 (min_date, max_date)，没数据返回 (None, None)."""
    sql = "SELECT MIN(date_key), MAX(date_key) FROM history WHERE api_name=?"
    args: list[Any] = [spec.api_name]
    if spec.ts_code_field is not None:
        sql += " AND ts_code=?"
        args.append(ts_code or "")
    with _conn() as c:
        row = c.execute(sql, args).fetchone()
    if not row or row[0] is None:
        return None, None
    return row[0], row[1]


def missing_segments(
    spec: HistorySpec,
    ts_code: str | None,
    start: str | None,
    end: str | None,
) -> list[tuple[str | None, str | None]]:
    """算请求区间中本地缺失的段（假定已有区间连续）。

    返回 [(seg_start, seg_end), ...]：
    - 本地空 → [(start, end_clamped)]
    - 请求左端比本地早 → 补左段
    - 请求右端比本地晚 → 补右段（截到"昨天"）
    """
    cutoff_today = today_key(spec.date_kind)
    end_clamped = end
    if end is None or end >= cutoff_today:
        end_clamped = prev_key(spec.date_kind, cutoff_today)
    # 用户请求 end < start_clamp 的情况（比如只问今天）→ 没有历史段需要补
    if start is not None and end_clamped is not None and start > end_clamped:
        return []

    local_min, local_max = coverage(spec, ts_code)
    if local_min is None or local_max is None:
        return [(start, end_clamped)]

    gaps: list[tuple[str | None, str | None]] = []
    if start is None or start < local_min:
        left_end = prev_key(spec.date_kind, local_min)
        gaps.append((start, left_end))
    if end_clamped is None or end_clamped > local_max:
        right_start = _next_key(spec.date_kind, local_max)
        gaps.append((right_start, end_clamped))
    return gaps


def _next_key(kind: str, key: str) -> str:
    if kind == "day":
        d = dt.datetime.strptime(key, "%Y%m%d").date() + dt.timedelta(days=1)
        return d.strftime("%Y%m%d")
    if kind == "month":
        y, m = int(key[:4]), int(key[4:])
        m += 1
        if m == 13:
            y, m = y + 1, 1
        return f"{y:04d}{m:02d}"
    if kind == "quarter":
        y, q = int(key[:4]), int(key[-1])
        q += 1
        if q == 5:
            y, q = y + 1, 1
        return f"{y}Q{q}"
    raise ValueError(f"unknown date_kind: {kind}")


# ----- stats / clear -----


def stats() -> dict[str, Any]:
    with _conn() as c:
        rows = c.execute(
            "SELECT api_name, COUNT(*), MIN(date_key), MAX(date_key)"
            " FROM history GROUP BY api_name ORDER BY COUNT(*) DESC"
        ).fetchall()
        total = c.execute("SELECT COUNT(*) FROM history").fetchone()
    return {
        "total_rows": total[0] or 0,
        "by_api": [
            {
                "api_name": r[0],
                "rows": r[1],
                "min_date": r[2],
                "max_date": r[3],
            }
            for r in rows
        ],
    }


def clear(api_name: str | None = None) -> int:
    with _conn() as c:
        if api_name:
            cur = c.execute("DELETE FROM history WHERE api_name=?", (api_name,))
        else:
            cur = c.execute("DELETE FROM history")
        return cur.rowcount
