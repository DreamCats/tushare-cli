#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${TUSHARE_CLI_REPO:-https://github.com/DreamCats/tushare-cli.git}"
INSTALL_DIR="${TUSHARE_CLI_DIR:-$HOME/.local/share/tushare-cli}"

need() {
    command -v "$1" >/dev/null 2>&1 || {
        echo "缺少依赖：$1，请先安装。"
        [ "$1" = "uv" ] && echo "  uv: https://docs.astral.sh/uv/"
        exit 1
    }
}

need uv
need git

# curl | bash 模式下没有本地仓库，clone 到 INSTALL_DIR；否则在当前目录就地安装
if [ -f "$(dirname "$0")/pyproject.toml" ] 2>/dev/null; then
    cd "$(dirname "$0")"
else
    if [ -d "$INSTALL_DIR/.git" ]; then
        echo "更新已有仓库：$INSTALL_DIR"
        git -C "$INSTALL_DIR" pull --ff-only
    else
        echo "克隆仓库到：$INSTALL_DIR"
        git clone "$REPO_URL" "$INSTALL_DIR"
    fi
    cd "$INSTALL_DIR"
fi

uv sync
uv tool install --reinstall --editable .

echo
echo "安装完成。"
echo "下一步："
echo "  1) 配置 token: tushare config set-token YOUR_TOKEN"
echo "  2) 试调用: tushare stock list --limit 5"
