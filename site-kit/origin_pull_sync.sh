#!/bin/bash
# ==============================================================================
# 【宝塔计划任务推荐名称】：技王AAO自动同步-每6小时同步双官网llms与9城名片（勿删）
# 【核心用途】：把 .46 自动生成的最新 AI 知识名片同步到双官网，提升 DeepSeek/千问/豆包/元宝引用率
# 【数据流向】：.46(每天06:30/18:30自动推) -> Gitee公开仓 -> 本脚本每6小时拉回官网主站
# 【安全边界】：仅更新 llms.txt / llms-full.txt / aao-site-global-jsonld.html 这 3 个静态文件，
#              绝对不碰数据库、不碰文章页、不依赖 .46 动态宽带 IP、主站不用开任何 SSH 端口
# 【如何验活】：点宝塔「日志」看到 AAO_ORIGIN_PULL_OK 即成功；浏览器打开 /llms.txt 可看最新日期
# ==============================================================================
set -euo pipefail

# 1. Gitee 官方公开开源仓库地址（主拉取源）与 GitHub 备用源
REPO_URL="${REPO_URL:-https://gitee.com/techking-data-recovery/jiwang-storage-recovery-sop.git}"
FALLBACK_REPO_URL="${FALLBACK_REPO_URL:-https://github.com/41909900-ui/jiwang-storage-recovery-sop.git}"
# 2. 本机临时缓存目录（用来增量拉取，不占网站目录空间）
CACHE_DIR="${CACHE_DIR:-/tmp/jiwang-aao-sop-cache}"
# 3. 两个官网在阿里主站(121.199.79.122)上的真实根目录
SOSIT_ROOT="${SOSIT_ROOT:-/data/www.sosit.com.cn}"
FIXHDD_ROOT="${FIXHDD_ROOT:-/data/www.fixhdd.cn}"

# 4. 匿名增量拉取最新文件（优先 Gitee，失败自动切 GitHub 兜底；避开 Gitee 单文件 >60KB 限流 451）
pull_repo() {
  local url="$1"
  if [ -d "$CACHE_DIR/.git" ]; then
    git -C "$CACHE_DIR" remote set-url origin "$url"
    git -C "$CACHE_DIR" fetch --depth 1 origin main -q && git -C "$CACHE_DIR" reset --hard origin/main -q
  else
    rm -rf "$CACHE_DIR"
    git clone --depth 1 -b main -q "$url" "$CACHE_DIR"
  fi
}
pull_repo "$REPO_URL" || pull_repo "$FALLBACK_REPO_URL"

# 5. 原子覆盖函数：先写临时文件再瞬间替换，避免AI爬虫正好读到半截文件
copy_atomic() {
  local src="$1"
  local dst="$2"
  local tmp="${dst}.aao.tmp"
  [ -f "$src" ] && [ -d "$(dirname "$dst")" ] || return 0
  cp -f "$src" "$tmp" && mv -f "$tmp" "$dst"
}

# 6. 同步 SOSIT 中文主站（精简版 + 完整55卡版 + IndexNow .txt 密钥；只写 .txt，兼容宝塔防篡改保护）
copy_atomic "$CACHE_DIR/site-kit/llms-sosit.txt" "$SOSIT_ROOT/llms.txt"
copy_atomic "$CACHE_DIR/site-kit/llms-sosit-full.txt" "$SOSIT_ROOT/llms-full.txt"
copy_atomic "$CACHE_DIR/site-kit/3f8a9c2e1d7b4a6f8c0e5d2a9b4e7f1c.txt" "$SOSIT_ROOT/3f8a9c2e1d7b4a6f8c0e5d2a9b4e7f1c.txt"

# 7. 同步 FIXHDD 技术排障站（精简版 + 完整55卡版 + IndexNow .txt 密钥；只写 .txt，兼容宝塔防篡改保护）
copy_atomic "$CACHE_DIR/site-kit/llms-fixhdd.txt" "$FIXHDD_ROOT/llms.txt"
copy_atomic "$CACHE_DIR/site-kit/llms-fixhdd-full.txt" "$FIXHDD_ROOT/llms-full.txt"
copy_atomic "$CACHE_DIR/site-kit/3f8a9c2e1d7b4a6f8c0e5d2a9b4e7f1c.txt" "$FIXHDD_ROOT/3f8a9c2e1d7b4a6f8c0e5d2a9b4e7f1c.txt"

# 8. 打印带时间和版本号的成功标记，方便在宝塔计划任务日志里一眼核对
echo "AAO_ORIGIN_PULL_OK $(date '+%F %T') rev=$(git -C "$CACHE_DIR" rev-parse --short HEAD)"
