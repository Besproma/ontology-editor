#!/usr/bin/env bash

set -euo pipefail

export GIT_PAGER=cat

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

REMOTE_NAME="${REMOTE_NAME:-origin}"
CURRENT_BRANCH="$(git branch --show-current)"
COMMIT_MESSAGE="${1:-feat: merge ontology editor into eragent}"

if [[ -z "$CURRENT_BRANCH" ]]; then
  echo "[push-pr] 无法识别当前分支"
  exit 1
fi

echo "[push-pr] 仓库根目录: $ROOT_DIR"
echo "[push-pr] 当前分支: $CURRENT_BRANCH"
echo "[push-pr] 远程仓库: $REMOTE_NAME"
echo "[push-pr] 提交信息: $COMMIT_MESSAGE"

echo "[push-pr] 清理本地产物"
rm -f .coverage
find "$ROOT_DIR" -type d \( -name ".pytest_cache" -o -name "__pycache__" \) -prune -exec rm -rf {} +

echo "[push-pr] 暂存变更"
git add -A

for path in ".coverage" "eragent-front/dist" "frontend/.next"; do
  git restore --staged "$path" >/dev/null 2>&1 || true
done

echo "[push-pr] 已暂存内容"
git diff --cached --stat

if git diff --cached --quiet; then
  echo "[push-pr] 没有可提交的变更，跳过 commit"
else
  echo "[push-pr] 创建提交"
  git commit -m "$COMMIT_MESSAGE"
fi

echo "[push-pr] 推送分支"
git push -u "$REMOTE_NAME" "$CURRENT_BRANCH"

REMOTE_URL="$(git remote get-url "$REMOTE_NAME")"
COMPARE_BASE="${REMOTE_URL%.git}"

if [[ "$COMPARE_BASE" == git@github.com:* ]]; then
  COMPARE_BASE="https://github.com/${COMPARE_BASE#git@github.com:}"
fi

if [[ "$COMPARE_BASE" == https://github.com/* ]]; then
  COMPARE_URL="${COMPARE_BASE}/compare/${CURRENT_BRANCH}?expand=1"
  echo "[push-pr] PR 地址:"
  echo "$COMPARE_URL"

  if [[ "${OPEN_PR:-0}" == "1" ]]; then
    open "$COMPARE_URL"
  fi
else
  echo "[push-pr] 已推送，但未识别为 GitHub 仓库，请手动创建 PR"
fi
