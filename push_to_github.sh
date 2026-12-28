#!/usr/bin/env bash
# Publish this folder as https://github.com/avashmohanty/slip-factor
# Uses the GitHub CLI (gh) when it is installed and signed in; otherwise falls
# back to plain git. No tokens are stored in this script. Run: ./push_to_github.sh
set -euo pipefail

OWNER="avashmohanty"
REPO_NAME="slip-factor"
DESCRIPTION="Learn each team's real slip from its own delivery history and re-forecast open commitments with honest P50/P80 dates. Python stdlib, CSV/JSON in, Markdown/CSV/HTML out."
TOPICS=(program-management project-management pmo forecasting estimation delivery-management python csv open-source)
URL="https://github.com/${OWNER}/${REPO_NAME}"

cd "$(dirname "$0")"
command -v git >/dev/null 2>&1 || { echo "git is required: https://git-scm.com/downloads"; exit 1; }

if ! git config user.email >/dev/null 2>&1; then
  echo "Set your git identity first, for example:"
  echo "  git config --global user.name  \"Your Name\""
  echo "  git config --global user.email \"you@example.com\""
  exit 1
fi

[ -d .git ] || git init -q
git checkout -q -B main 2>/dev/null || git symbolic-ref HEAD refs/heads/main
git add -A
if git diff --cached --quiet; then
  echo "Nothing new to commit."
else
  git commit -q -m "Release ${REPO_NAME} 1.0.0"
  echo "Committed."
fi

if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  if ! gh repo view "${OWNER}/${REPO_NAME}" >/dev/null 2>&1; then
    gh repo create "${OWNER}/${REPO_NAME}" --public --description "${DESCRIPTION}"
  fi
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "${URL}.git"
  git push -u origin main
  topic_args=()
  for t in "${TOPICS[@]}"; do topic_args+=(--add-topic "$t"); done
  gh repo edit "${OWNER}/${REPO_NAME}" --description "${DESCRIPTION}" "${topic_args[@]}"
else
  echo "GitHub CLI not found or not signed in, using plain git."
  echo "If the repo does not exist yet, create an empty public repo named ${REPO_NAME} at https://github.com/new"
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "${URL}.git"
  git push -u origin main
  echo "Add the description and topics in the repo's About panel:"
  echo "  Description: ${DESCRIPTION}"
  echo "  Topics: ${TOPICS[*]}"
fi

echo ""
echo "Done: ${URL}"
