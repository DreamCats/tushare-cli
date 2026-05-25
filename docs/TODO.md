# TODO

## 飞书集成（暂缓）

将 Tushare 数据落地到飞书（多维表格 / 文档 / 群机器人），让团队可以直接消费。

可参考 `../dev-connect` 中的飞书相关命令：

- **多维表格写入**：日线、龙虎榜、北向资金按表追加，前端图表自动刷新
- **群机器人推送**：每日尾盘把指数收益、涨跌停板、行业资金流推送到群
- **文档周报**：自动汇编一周宏观（CPI/PPI/M2/PMI）+ 美债收益率走势

切入路径：

1. 复用 `common/client.py` 取数 + 本地缓存
2. 在 `commands/` 下加 `feishu.py`（命令组 `tushare feishu push-bitable / push-bot / weekly-doc`）
3. 凭据走 `~/.config/tushare-cli/config.yaml` 的新增字段，或单独走 `~/.config/feishu/...`

## 数据落地（候选）

- `cache.db` 之外，提供 `tushare export ...` 命令把行情/财务批量导出为 Parquet/CSV，方便 pandas/polars 离线分析
- `tushare sync ...` 增量更新：按 `trade_date` 滚动追加，跑批友好

## 其他

- `tushare watchlist ...`：本地自选股 + 一键 daily/metrics/flow 拉取
- `tushare backtest ...`：极简回测脚手架（指数对标 + 等权组合）
