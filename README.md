# tushare-cli

Tushare Pro 数据 CLI，面向 LLM Agent 友好。

## 安装

**一键安装**（需要先装 [uv](https://docs.astral.sh/uv/) 和 git）：

```bash
curl -fsSL https://raw.githubusercontent.com/DreamCats/tushare-cli/main/install.sh | bash
```

或克隆后本地安装：

```bash
git clone git@github.com:DreamCats/tushare-cli.git
cd tushare-cli
./install.sh
```

或纯手动：

```bash
uv sync
uv tool install --editable .
```

## 配置

```bash
tushare config set-token YOUR_TUSHARE_TOKEN
tushare config show
```

token 保存在 `~/.config/tushare-cli/config.yaml`。

## 用法

```bash
# 股票列表
tushare stock list --exchange SSE --limit 10

# 日线行情（贵州茅台最近一个月）
tushare bar daily 600519.SH --start 20251024 --end 20251124

# 某日全市场日线（收盘统计）
tushare bar daily --trade-date 20260715

# 同花顺概念资金流
tushare flow concept-ths --trade-date 20260715

# JSON 输出（Agent 友好）
tushare --json stock list --limit 5
```

## 文档

- [docs/README.md](docs/README.md) — 资料索引
- [docs/permissions.md](docs/permissions.md) — 积分权限表
- [docs/api-catalog.md](docs/api-catalog.md) — 接口目录

## 工程参考

仿照 [`../dev-connect`](../dev-connect) 的范式构建，详见 [AGENTS.md](AGENTS.md)。
