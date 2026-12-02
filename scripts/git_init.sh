#!/usr/bin/env bash
# Начальное состояние в Git. Проверка на секреты перед публикацией.
set -e
git init -b main
git add .
git status --short
if git ls-files | grep -E '(^|/)\.env$|mcp\.json$'; then echo "СЕКРЕТЫ В ИНДЕКСЕ!"; exit 1; fi
git commit -m "chore: каркас проекта, план MVP, API дневника тренировок"
