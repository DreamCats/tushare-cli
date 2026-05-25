"""Tushare Pro HTTP 客户端（含短期 KV 缓存 + 长期行存）."""

from __future__ import annotations

from typing import Any

import httpx

from tushare_cli.common import cache, history
from tushare_cli.common.config import load, require_token
from tushare_cli.common.exceptions import ApiError, HttpError


def call(
    api_name: str,
    params: dict[str, Any] | None = None,
    fields: str | list[str] | None = None,
    cache_ttl: int | None = None,
) -> list[dict[str, Any]]:
    """调用 Tushare Pro 接口，返回 list[dict].

    路由策略：
    - 在 history.SPECS 白名单内 → 走长期层（区间补全 + 当日合并）
    - 否则 → 走短期 KV 缓存（TTL 按 api_name 分档）
    TUSHARE_CLI_NO_CACHE=1 同时禁用两层，强制实时网络。
    """
    clean_params = {k: v for k, v in (params or {}).items() if v is not None}

    spec = history.spec_for(api_name)
    if spec is not None and not cache.disabled():
        return _call_history(spec, clean_params, fields)

    return _call_kv(api_name, clean_params, fields, cache_ttl)


def _call_kv(
    api_name: str,
    params: dict[str, Any],
    fields: str | list[str] | None,
    cache_ttl: int | None,
) -> list[dict[str, Any]]:
    ttl = cache.ttl_for(api_name) if cache_ttl is None else cache_ttl
    cached = cache.get(api_name, params, ttl=ttl)
    if cached is not None:
        return cached
    rows = _http_post(api_name, params, fields)
    cache.put(api_name, params, rows)
    return rows


def _call_history(
    spec: history.HistorySpec,
    params: dict[str, Any],
    fields: str | list[str] | None,
) -> list[dict[str, Any]]:
    """长期层入口：补全本地缺失段 + 拉当日数据 + 区间合并返回."""
    start = params.get(spec.req_start_param)
    end = params.get(spec.req_end_param)
    ts_code = params.get(spec.req_ts_code_param) if spec.req_ts_code_param else None
    # 长期层只支持「按区间查」的语义；若调用方传了某些点查参数
    # （如 trade_date / ann_date / period），退化走 KV，免得复杂度炸裂
    if not start and not end and not _is_pure_range_query(spec, params):
        return _call_kv(spec.api_name, params, fields, None)

    # 1. 补本地缺失的历史段
    for seg_start, seg_end in history.missing_segments(spec, ts_code, start, end):
        seg_params = _seg_params(spec, params, seg_start, seg_end)
        rows = _http_post(spec.api_name, seg_params, fields)
        history.put_rows(spec, rows, ts_code_override=ts_code)

    # 2. 本地回读历史段
    historical = history.query(spec, ts_code, start, end)

    # 3. 当日合并：若 end 触及今天，单独取一次（不入库）
    today = history.today_key(spec.date_kind)
    need_today = end is None or end >= today
    today_rows: list[dict[str, Any]] = []
    if need_today and (start is None or start <= today):
        today_params = _seg_params(spec, params, today, today)
        today_rows = _http_post(spec.api_name, today_params, fields)

    return today_rows + historical


def _is_pure_range_query(spec: history.HistorySpec, params: dict[str, Any]) -> bool:
    """允许「不带任何起止」的兜底调用（如 macro shibor 全量），其他点查走 KV."""
    point_query_keys = {"trade_date", "ann_date", "period", "date"}
    return not (point_query_keys & params.keys())


def _seg_params(
    spec: history.HistorySpec,
    base: dict[str, Any],
    seg_start: str | None,
    seg_end: str | None,
) -> dict[str, Any]:
    out = dict(base)
    if seg_start is not None:
        out[spec.req_start_param] = seg_start
    if seg_end is not None:
        out[spec.req_end_param] = seg_end
    return out


def _http_post(
    api_name: str,
    params: dict[str, Any],
    fields: str | list[str] | None,
) -> list[dict[str, Any]]:
    token = require_token()
    config = load()
    payload: dict[str, Any] = {
        "api_name": api_name,
        "token": token,
        "params": {k: v for k, v in params.items() if v is not None},
    }
    if fields:
        payload["fields"] = ",".join(fields) if isinstance(fields, list) else fields

    try:
        resp = httpx.post(config.api_url, json=payload, timeout=config.timeout)
        resp.raise_for_status()
    except httpx.HTTPError as e:
        raise HttpError(f"调用 {api_name} 失败：{e}") from e

    body = resp.json()
    if body.get("code") != 0:
        raise ApiError(f"{api_name}: {body.get('msg')}")

    data = body.get("data") or {}
    cols: list[str] = data.get("fields") or []
    items: list[list[Any]] = data.get("items") or []
    return [dict(zip(cols, row, strict=False)) for row in items]
