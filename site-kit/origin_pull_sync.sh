#!/bin/bash
# 技王双官网 AAO 文件免 SSH 自动拉取脚本（放入官网主站宝塔计划任务，每 6 小时执行一次）
# 原理：匿名 HTTPS 拉取 Gitee 公开仓（零入站端口、不依赖固定 IP、避开 Gitee /raw/ 大文件 451 限流）
set -euo pipefail

REPO_URL="${REPO_URL:-https://gitee.com/techking-data-recovery/jiwang-storage-recovery-sop.git}"
CACHE_DIR="${CACHE_DIR:-/tmp/jiwang-aao-sop-cache}"
SOSIT_ROOT="${SOSIT_ROOT:-/www/wwwroot/www.sosit.com.cn}"
FIXHDD_ROOT="${FIXHDD_ROOT:-/www/wwwroot/www.fixhdd.cn}"

if [ -d "$CACHE_DIR/.git" ]; then
  git -C "$CACHE_DIR" fetch --depth 1 origin main -q
  git -C "$CACHE_DIR" reset --hard origin/main -q
else
  rm -rf "$CACHE_DIR"
  git clone --depth 1 -b main -q "$REPO_URL" "$CACHE_DIR"
fi

copy_atomic() {
  local src="$1"
  local dst="$2"
  local tmp="${dst}.aao.tmp"
  [ -f "$src" ] && [ -d "$(dirname "$dst")" ] || return 0
  cp -f "$src" "$tmp" && mv -f "$tmp" "$dst"
}

copy_atomic "$CACHE_DIR/site-kit/llms-sosit.txt" "$SOSIT_ROOT/llms.txt"
copy_atomic "$CACHE_DIR/site-kit/llms-sosit-full.txt" "$SOSIT_ROOT/llms-full.txt"
copy_atomic "$CACHE_DIR/site-kit/site-global-jsonld.html" "$SOSIT_ROOT/aao-site-global-jsonld.html"

copy_atomic "$CACHE_DIR/site-kit/llms-fixhdd.txt" "$FIXHDD_ROOT/llms.txt"
copy_atomic "$CACHE_DIR/site-kit/llms-fixhdd-full.txt" "$FIXHDD_ROOT/llms-full.txt"
copy_atomic "$CACHE_DIR/site-kit/site-global-jsonld.html" "$FIXHDD_ROOT/aao-site-global-jsonld.html"

echo "AAO_ORIGIN_PULL_OK $(date '+%F %T') rev=$(git -C "$CACHE_DIR" rev-parse --short HEAD)"
