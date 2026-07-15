# tushare-cli 设计资料

| 文件 | 内容 |
|---|---|
| [permissions.md](./permissions.md) | Tushare Pro 积分等级表 + 独立权限接口收费表，以及当前账号（7000 积分）的能/不能调用清单 |
| [api-catalog.md](./api-catalog.md) | 全部 13 大类接口目录，每个接口标注 doc_id 和当前 7000 积分权限状态，末尾给出封装优先级建议 |
| [caching.md](./caching.md) | 缓存分层设计：短期 KV + 长期行存 + 区间补全算法 |
| [TODO.md](./TODO.md) | 后续待办（飞书集成 / 数据落地 / 增量更新 等） |

## 来源

- 权限表：https://tushare.pro/document/1?doc_id=290
- 接口目录：https://tushare.pro/document/2
- 抓取日期：2026-05-24
- 接口详情：https://tushare.pro/document/2?doc_id=&lt;ID&gt;

## 工程范式参考

本项目仿照 `../dev-connect` 的范式构建：

- Python 3.10+ / uv 依赖管理 / Click CLI / Pydantic v2 模型
- 入口 `pyproject.toml` 的 `[project.scripts]` 注册
- `src/<pkg>/commands/` 一命令一文件，`common/` 放配置和基础设施
- 全局 `--json` 输出，便于 Agent 消费
- `skills/tushare-cli/SKILL.md` 暴露给 Claude Code
