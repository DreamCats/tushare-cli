# 缓存设计

tushare-cli 用**两层缓存**，都落在 `~/.config/tushare-cli/cache.db`（SQLite，单文件）。

```
┌──────────────────────────────────────────────────────────────┐
│            tushare_cli.common.client.call()                  │
└──────────────────────────────────────────────────────────────┘
              │                            │
   走 KV 短期缓存                  走长期行存（区间补全）
              │                            │
              ▼                            ▼
   ┌──────────────────────┐    ┌────────────────────────┐
   │ cache 表             │    │ history 表             │
   │ key = sha256(api+p)  │    │ PK (api, ts_code, date)│
   │ fetched_at + data    │    │ 行级落地，永久缓存     │
   │ 按 api 分档 TTL      │    │ 当日数据不入库         │
   └──────────────────────┘    └────────────────────────┘
```

## 短期 KV 缓存（`common/cache.py`）

整次请求当一个 blob 存，键 = `sha256(api_name + sorted_params)`。

TTL 按 `api_name` 分档（`TTL_BY_API`）：

| 接口 | TTL | 理由 |
|---|---|---|
| `trade_cal` | 30d | 一年一发 |
| `stock_basic` / `fut_basic` / `cb_basic` / `fund_basic` / `index_basic` / `stock_company` / `fund_manager` | 7d | 上市/退市才变 |
| `dc_index` / `ths_index` | 7d | 概念板块名册变化慢 |
| `dc_member` / `ths_member` | 24h | 成员调整偶尔发生 |
| `top_list` / `top_inst` / `limit_list_d` / `limit_step` / `limit_strongest` | 1h | 盘中会反复刷新 |
| `ths_hot` / `dc_hot` | 30min | 实时热度榜 |
| 其余 | 24h | `DEFAULT_TTL` |

## 长期行存（`common/history.py`）

时间序列接口走这一层：daily / weekly / monthly / *_basic 之外的所有 `*_daily`、财务报告期、宏观月频/季频、利率、美债等。完整白名单见 `SPECS` 字典。

**核心算法：区间补全**

```
请求 [start, end] for ts_code = X
  ↓
1. 查本地 history 表，取 (min_date, max_date)
2. 算缺失段：
     - 左段 (start, min_date - 1) —— 若 start < min_date
     - 右段 (max_date + 1, min(end, yesterday)) —— 若 end > max_date
3. 对每个缺失段 HTTP 请求，按行落地
4. 本地回读 [start, end] 范围
5. 若 end >= today，单独拉一次当日（不入库）合并返回
```

**关键不变量**：

- `date_key >= today` 的行**永远不落库**，避免盘中数据污染历史
- 假设本地已覆盖区间是**连续**的（即 [min_date, max_date] 之间不留洞）
  - 该假设对「持续从某起点往后追加」的研究场景成立
  - 若想跳着请求保证正确性，得改用 `coverage` 表显式记录已请求过的区间，本期未做

## 全局开关

| 入口 | 效果 |
|---|---|
| `tushare --no-cache <cmd>` | 单次跳过两层缓存 |
| `TUSHARE_CLI_NO_CACHE=1` | 进程级禁用，写入也跳过 |

## 管理命令

```bash
tushare cache stats                  # 分层展示：短期条数 + 长期行数 + 每个 api 范围
tushare cache clear                  # 清两层全部
tushare cache clear --layer short    # 只清短期
tushare cache clear --layer history  # 只清长期
tushare cache clear --api daily      # 只清某接口（同时作用两层）
```

## 不走长期层的常见情况

- **点查参数**：传了 `trade_date` / `ann_date` / `period` 这类「单点」参数 → 退化到 KV 短期缓存
- **接口未在 `SPECS` 白名单内**：所有 `*_basic` / `trade_cal` / `concept *` 等
- **当日请求**：`end_date >= today` 的部分单独取，不落库

## 后续优化（TODO）

- `coverage` 表：记录每段「已请求过」的区间，支持跳着请求的精确缺失计算
- 非交易日感知：用 `trade_cal` 把缺失段进一步过滤，减少空请求
- Parquet 归档：长期行存按年份/接口 dump 成列式文件，方便 pandas/polars 直接读
