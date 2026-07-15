---
name: tushare-cli
description: 查询 Tushare Pro 数据（A 股行情/财务/资金流/龙虎榜/指数/基金/可转债/期货/宏观）时使用。
---

# tushare-cli

调用 Tushare Pro 数据接口的 CLI。当前账号 7000 积分，覆盖 A 股日频行情、财务、资金流、概念板块、龙虎榜、指数、基金、可转债、期货日频、宏观经济等。

## 通用约定

- 所有命令支持 `--json` 输出 `{"count": N, "items": [...]}`
- 股票代码格式：`600519.SH`（上交所）/ `000001.SZ`（深交所）/ `430047.BJ`（北交所）
- 个股参数（`stock` / `bar` / `fina` / `flow stock*` / `tops`）支持三种写法：
  完整 ts_code（`600519.SH`）、6 位 symbol（`600519`）、中文名（`贵州茅台`）；
  重名会列候选要求用 ts_code 消歧。基金/可转债/指数/期货只接受 ts_code
- 日期格式：`YYYYMMDD`（如 `20251124`）；季度 `YYYYQ4`；月份 `YYYYMM`
- 出错时 `--verbose` 看完整错误栈
- 两层 SQLite 缓存（`~/.config/tushare-cli/cache.db`）：
  - 短期 KV：`*_basic` / `trade_cal` / 当日榜单 → TTL 按 api 分档（30min ~ 30d）
  - 长期行存：`daily` / `*_daily` / 财务 / 宏观月频季频 / 利率 → 历史永久缓存，区间补全
- 历史数据查过一次后再请求同区间几乎无网络开销；当日数据仍走实时
- `--no-cache` 单次强制刷新；`TUSHARE_CLI_NO_CACHE=1` 进程级禁用
- 缓存管理：`tushare cache stats` / `tushare cache clear [--layer short|history|all] [--api X]`

## 命令清单（已实现）

### config
```bash
tushare config show
tushare config set-token YOUR_TOKEN
```

### stock —— 股票基础
```bash
tushare stock list [--exchange SSE|SZSE|BSE] [--list-status L|D|P] [--limit N]
tushare stock info TS_CODE
tushare stock calendar [--start YYYYMMDD] [--end YYYYMMDD] [--exchange SSE]
```

### bar —— 行情
```bash
tushare bar daily   [TS_CODE] [--trade-date YYYYMMDD] [--start YYYYMMDD] [--end YYYYMMDD]
tushare bar weekly  TS_CODE [--start ...] [--end ...]
tushare bar monthly TS_CODE [--start ...] [--end ...]
tushare bar adj     [--ts-code TS_CODE] [--trade-date YYYYMMDD]
tushare bar metrics [TS_CODE] [--trade-date ...] [--start ...] [--end ...]
```

### fina —— 财务
```bash
tushare fina income     TS_CODE [--period 20231231] [--start ...] [--end ...]
tushare fina bs         TS_CODE [--period ...]      # 资产负债表
tushare fina cf         TS_CODE [--period ...]      # 现金流量表
tushare fina indicator  TS_CODE [--period ...]      # ROE/ROA/毛利率
tushare fina forecast   [--ts-code ...] [--ann-date ...] [--period ...]
tushare fina express    [--ts-code ...] [--period ...]
tushare fina dividend   [--ts-code ...] [--ann-date ...]
tushare fina disclosure [--ts-code ...] [--end-date ...]
```

### flow —— 资金流
```bash
tushare flow stock        [--ts-code ...] [--trade-date ...] [--start ...] [--end ...]
tushare flow stock-dc     [--ts-code ...] [--trade-date ...]   # 东财个股
tushare flow stock-ths    [--ts-code ...] [--trade-date ...]   # 同花顺个股
tushare flow market       [--trade-date ...]                   # 大盘资金流
tushare flow industry-ths [--ts-code ...] [--trade-date ...]   # 同花顺行业
tushare flow concept-ths  [--ts-code ...] [--trade-date ...]   # 同花顺概念
tushare flow industry-dc  [--ts-code ...] [--trade-date ...]   # 东财板块
tushare flow hsgt         [--trade-date ...]                   # 沪深港通
```

### tops —— 龙虎榜与涨跌停
```bash
tushare tops daily     [--ts-code ...] [--trade-date ...]      # top_list
tushare tops inst      [--ts-code ...] [--trade-date ...]      # top_inst
tushare tops limit     [--ts-code ...] [--trade-date ...] [--limit-type U|D|Z]
tushare tops step      [--ts-code ...] [--trade-date ...]      # 连板天梯
tushare tops strongest [--trade-date ...]                      # 强势股池
```

### concept —— 概念板块
```bash
tushare concept dc-list                        # 东财概念列表
tushare concept dc-members --ts-code BK0123
tushare concept ths-list                       # 同花顺概念列表
tushare concept ths-members --ts-code 885000.TI
tushare concept hot-ths --trade-date YYYYMMDD
tushare concept hot-dc  --trade-date YYYYMMDD
```

### index —— 指数
```bash
tushare index basic   [--market SSE|SZSE|CSI|SW]
tushare index daily   TS_CODE [--start ...] [--end ...]
tushare index weekly  TS_CODE [--start ...] [--end ...]
tushare index monthly TS_CODE [--start ...] [--end ...]
tushare index weight  --index-code TS_CODE [--start ...] [--end ...]
tushare index sw      --ts-code 801010.SI [--start ...] [--end ...]    # 申万
tushare index ci      --ts-code 005001.CI [--start ...] [--end ...]    # 中信
tushare index metrics TS_CODE [--start ...] [--end ...]                # index_dailybasic
tushare index global  [--ts-code XIN9] [--start ...]                    # 全球指数
```

### fund —— 基金
```bash
tushare fund list      [--market O|E] [--status L|D|I]
tushare fund nav       --ts-code TS_CODE [--start ...] [--end ...]
tushare fund share     --ts-code TS_CODE [--start ...] [--end ...]
tushare fund portfolio --ts-code TS_CODE [--period ...]
tushare fund manager   [--ts-code ...] [--name ...]
tushare fund div       [--ts-code ...] [--ann-date ...]
```

### cb —— 可转债
```bash
tushare cb list   [--ts-code ...]
tushare cb issue  [--ts-code ...] [--ann-date ...]
tushare cb daily  TS_CODE [--start ...] [--end ...]
tushare cb call   [--ts-code ...] [--call-type ...]
tushare cb rate   [--ts-code ...]
```

### future —— 期货（日频）
```bash
tushare future list     [--exchange CFFEX|SHFE|DCE|CZCE|INE|GFEX] [--fut-type 1|2]
tushare future daily    [--ts-code ...] [--trade-date ...] [--exchange ...]
tushare future holding  [--symbol RB] [--trade-date ...]   # 持仓排名
tushare future wsr      [--symbol RB] [--trade-date ...]   # 仓单日报
tushare future settle   [--ts-code ...] [--trade-date ...] [--params 0|1]
tushare future mapping  [--ts-code RB.SHF] [--trade-date ...]  # 主力连续
```

### macro —— 宏观经济
```bash
tushare macro shibor   [--start ...] [--end ...]
tushare macro lpr      [--start ...] [--end ...]
tushare macro libor    [--start ...] [--end ...] [--curr-type USD]
tushare macro hibor    [--start ...] [--end ...]
tushare macro gdp      [--start-q 2024Q1] [--end-q 2024Q4]
tushare macro cpi      [--start-m 202401] [--end-m 202412]
tushare macro ppi      [--start-m ...] [--end-m ...]
tushare macro money    [--start-m ...] [--end-m ...]   # M0/M1/M2
tushare macro sf       [--start-m ...] [--end-m ...]   # 社融
tushare macro pmi      [--start-m ...] [--end-m ...]
tushare macro us-tycr  [--start ...] [--end ...]       # 美债收益率曲线
tushare macro us-trycr [--start ...] [--end ...]       # 实际收益率曲线
tushare macro us-tltr  [--start ...] [--end ...]       # 长期利率
```

### cache —— 本地缓存
```bash
tushare cache stats                       # 短期 KV + 长期行存分层展示
tushare cache clear                       # 清两层全部
tushare cache clear --layer short         # 只清短期
tushare cache clear --layer history       # 只清长期
tushare cache clear --api daily           # 只清某接口（两层）
```

## Agent 调用模式

```python
import subprocess, json

def run_tushare(cmd: str) -> dict:
    r = subprocess.run(
        f"tushare --json {cmd}", shell=True, capture_output=True, text=True
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout)

# 例：查贵州茅台最近一年日线
bars = run_tushare("bar daily 600519.SH --start 20241124 --end 20251124")
for row in bars["items"][:5]:
    print(row["trade_date"], row["close"], row["pct_chg"])
```

## 常见任务示例

| 任务 | 命令 |
|---|---|
| 查 A 股上交所前 10 只股票 | `tushare stock list --exchange SSE --limit 10` |
| 查贵州茅台基本信息 | `tushare stock info 贵州茅台`（等价于 `600519.SH`） |
| 查 2025 年 11 月交易日 | `tushare stock calendar --start 20251101 --end 20251130` |
| 查茅台最近一年日线 | `tushare bar daily 600519.SH --start 20241124 --end 20251124` |
| 查某日全市场日线 | `tushare bar daily --trade-date 20260715` |
| 查某日同花顺概念资金流 | `tushare flow concept-ths --trade-date 20260715` |
| 查茅台某日 PE/PB/市值 | `tushare bar metrics 600519.SH --trade-date 20251124` |
| 查复权因子 | `tushare bar adj --ts-code 600519.SH` |
| 查茅台 2023 年报指标 | `tushare fina indicator 600519.SH --period 20231231` |
| 当日北向资金流入 | `tushare flow hsgt --trade-date 20251124` |
| 当日龙虎榜 | `tushare tops daily --trade-date 20251124` |
| 沪深 300 周线 | `tushare index weekly 000300.SH --start 20240101` |
| 最近一年 CPI | `tushare macro cpi --start-m 202405 --end-m 202504` |
| 美债 10 年收益率 | `tushare macro us-tycr --start 20250101` |

## 参考

- 项目仓库：`/Users/bytedance/Work/tools/cli/tushare-cli`
- 权限范围：[docs/permissions.md](../../docs/permissions.md)
- 接口目录：[docs/api-catalog.md](../../docs/api-catalog.md)
