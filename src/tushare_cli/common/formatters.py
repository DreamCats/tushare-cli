"""输出格式化：JSON / 简单表格."""

from __future__ import annotations

import json
from typing import Any

import click


def emit(rows: list[dict[str, Any]], json_output: bool) -> None:
    """统一输出：json_output 为 True 时输出 JSON，否则简单表格."""
    if json_output:
        click.echo(
            json.dumps(
                {"count": len(rows), "items": rows},
                ensure_ascii=False,
                indent=2,
                default=str,
            )
        )
        return

    if not rows:
        click.echo("（空）")
        return

    cols = list(rows[0].keys())
    widths = {
        c: max(len(str(c)), *(len(str(r.get(c, ""))) for r in rows)) for c in cols
    }
    header = "  ".join(c.ljust(widths[c]) for c in cols)
    sep = "  ".join("-" * widths[c] for c in cols)
    click.echo(header)
    click.echo(sep)
    for r in rows:
        click.echo("  ".join(str(r.get(c, "")).ljust(widths[c]) for c in cols))
    click.echo(f"\n共 {len(rows)} 条")
