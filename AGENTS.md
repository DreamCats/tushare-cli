# AGENTS.md — tushare-cli 项目指南

## 项目概述

tushare-cli 是 Tushare Pro 数据 CLI，封装 HTTP API，对 LLM Agent 友好。Python 实现，uv 管理。所有命令默认支持 `--json` 输出，便于 Agent 用 `subprocess + json.loads` 消费。

当前 Tushare 账号积分：**7000**（2026-07-15 已实测 6000 分资金流接口，详见 [docs/permissions.md](docs/permissions.md)）

## 架构

```
src/tushare_cli/
├── cli.py              # 入口，组装子命令，全局选项（--json, --no-cache, --verbose）
├── common/             # 共享基础设施（被所有模块依赖）
│   ├── client.py       # Tushare HTTP 客户端 + 长短期缓存路由
│   ├── cache.py        # 短期 KV 缓存（按 api_name 分档 TTL）
│   ├── history.py      # 长期行存（区间补全，永久缓存历史数据）
│   ├── config.py       # YAML 配置读写，路径 ~/.config/tushare-cli/
│   ├── exceptions.py   # 统一异常体系
│   └── formatters.py   # JSON / 表格输出
├── commands/           # 命令模块（一命令一文件）
│   ├── config_cmd.py   # config show / set-token
│   ├── cache_cmd.py    # cache stats / clear
│   ├── stock.py        # 股票基础：列表、公司、交易日历
│   ├── bar.py          # 行情：日/周/月线、复权、每日指标
│   ├── fina.py         # 财务：三大报表、指标、预告、快报、分红、披露
│   ├── flow.py         # 资金流：个股、板块、行业、大盘、北向
│   ├── tops.py         # 龙虎榜、涨跌停（含连板天梯、强势股池）
│   ├── concept.py      # 概念板块：DC / THS + 热门
│   ├── index_cmd.py    # 指数：基本/行情/成分/权重/申万/中信/全球
│   ├── fund.py         # 基金：列表/净值/份额/持仓/经理/分红
│   ├── cb.py           # 可转债：基本/发行/日线/赎回/转股价
│   ├── future.py       # 期货：合约/日线/持仓/仓单/结算/主力连续
│   └── macro.py        # 宏观：利率/GDP/CPI/PPI/M2/社融/PMI/美债
└── models.py           # 共享数据模型（AppConfig）
```

## 依赖方向

```
cli → commands → common
```

- 上层导入下层，下层禁止导入上层
- commands 之间互不依赖
- 共享逻辑下沉到 common（HTTP 客户端、配置、输出格式化）

## 命令设计

所有命令支持 `--json` 输出结构化数据。完整命令清单见 `tushare --help` 或 [skills/tushare-cli/SKILL.md](skills/tushare-cli/SKILL.md)。

```bash
# 全局选项
tushare [--json] [--no-cache] [--verbose] <group> <cmd> ...

# 命令组
stock | bar | fina | flow | tops | concept | index | fund | cb | future | macro
config | cache
```

## 缓存层（两层）

| 层 | 模块 | 适用接口 | 失效策略 |
|---|---|---|---|
| 短期 KV | `common/cache.py` | `*_basic` / `trade_cal` / 当日榜单 / 点查 | TTL 按 api 分档（30min ~ 30d） |
| 长期行存 | `common/history.py` | `daily` / `*_daily` / 财务 / 宏观月频季频 / 利率 | 按行落地，历史永久；当日不入库 |

- 两层共享同一个 `~/.config/tushare-cli/cache.db`
- `client.call()` 根据 `history.SPECS` 白名单自动路由
- 长期层的区间补全只补缺失段（左段 / 右段），不重复请求已有数据
- 当日数据 (`date_key >= today`) 单独取，不入历史层，避免盘中快照污染
- 跳过两层：`tushare --no-cache ...` 或 `TUSHARE_CLI_NO_CACHE=1`
- 管理命令：`tushare cache stats` / `tushare cache clear [--layer short|history|all] [--api X]`
- 完整设计见 [docs/caching.md](docs/caching.md)

## Agent 使用模式

```python
import subprocess, json

def run_tushare(cmd: str) -> dict:
    result = subprocess.run(
        f"tushare --json {cmd}", shell=True, capture_output=True, text=True
    )
    return json.loads(result.stdout)

stocks = run_tushare("stock list --exchange SSE --limit 10")
bars   = run_tushare("bar daily 600519.SH --start 20240101 --end 20241231")
market = run_tushare("bar daily --trade-date 20260715")
income = run_tushare("fina income 600519.SH --period 20231231")
```

## 配置文件

```
~/.config/tushare-cli/config.yaml
```

```yaml
token: "你的 token"
api_url: "http://api.tushare.pro"
timeout: 30
```

## HTTP 调用约定

Tushare Pro 统一走 POST `http://api.tushare.pro`，body：

```json
{
  "api_name": "stock_basic",
  "token":    "...",
  "params":   {"exchange": "SSE"},
  "fields":   "ts_code,symbol,name"
}
```

返回：

```json
{"code": 0, "msg": null, "data": {"fields": [...], "items": [[...], ...]}}
```

`common/client.py` 把 `items` × `fields` 还原成 `list[dict]`。

## 开发规则

- 格式化：`ruff format`（行宽 88）
- Lint：`ruff check`
- 类型检查：`mypy --strict`
- 提交前：`make lint && make format`
- 注释只写"为什么"，不写"做什么"
- pydantic 模型放 `models.py`，CLI 逻辑放 `cli.py`，命令放 `commands/`

## 添加新命令

1. 创建 `src/tushare_cli/commands/<group>.py`（按接口组分组，一组一文件）
2. 实现纯函数：接收参数 → 调 `common.client.call(api_name, params, fields)` → 输出
3. 在 `cli.py` 中注册：`@main.group()` + `@<group>.command()`
4. 遵循依赖方向，HTTP 调用统一走 `common.client`

## Skills

```
skills/tushare-cli/SKILL.md
```

让 Claude Code 在对话里直接调用 tushare-cli 查数据。

## 技术栈

Python 3.10+ / uv / click / pydantic / pyyaml / httpx / ruff / mypy

## 参考资料

- [docs/permissions.md](docs/permissions.md) —— 积分权限对应表
- [docs/api-catalog.md](docs/api-catalog.md) —— 全部接口目录 + doc_id
- 接口详情：https://tushare.pro/document/2?doc_id=&lt;ID&gt;
