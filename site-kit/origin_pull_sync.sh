#!/bin/bash
# 技王双官网 AAO 文件免 SSH 自动拉取脚本（放入官网主站宝塔计划任务，每 6 小时执行一次）
# 用法：将 RAW_BASE 改为你的 Gitee/GitHub 仓库 Raw 地址，并核对两个网站根目录路径
set -euo pipefail

RAW_BASE="${RAW_BASE:-https://gitee.com/techking-data-recovery/jiwang-storage-recovery-sop/raw/main/site-kit}"
SOSIT_ROOT="${SOSIT_ROOT:-/www/wwwroot/www.sosit.com.cn}"
FIXHDD_ROOT="${FIXHDD_ROOT:-/www/wwwroot/www.fixhdd.cn}"

fetch_atomic() {
  local url="$1" dst="$2" tmp="${dst}.aao.tmp"
  [ -d "$(dirname "$dst")" ] || return 0
  curl -fsSL --max-time 20 "$url" -o "$tmp"
  [ -s "$tmp" ] && mv -f "$tmp" "$dst" || rm -f "$tmp"
}

fetch_atomic "$RAW_BASE/llms-sosit.txt" "$SOSIT_ROOT/llms.txt"
fetch_atomic "$RAW_BASE/llms-sosit-full.txt" "$SOSIT_ROOT/llms-full.txt"
fetch_atomic "$RAW_BASE/site-global-jsonld.html" "$SOSIT_ROOT/aao-site-global-jsonld.html"

fetch_atomic "$RAW_BASE/llms-fixhdd.txt" "$FIXHDD_ROOT/llms.txt"
fetch_atomic "$RAW_BASE/llms-fixhdd-full.txt" "$FIXHDD_ROOT/llms-full.txt"
fetch_atomic "$RAW_BASE/site-global-jsonld.html" "$FIXHDD_ROOT/aao-site-global-jsonld.html"
echo "AAO_ORIGIN_PULL_OK $(date '+%F %T')"
