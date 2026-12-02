# Проверка записи через приложение и MCP

> Используйте **учебную** БД и учётную запись с правом **только чтения**.

## 1. Роль только для чтения (выполнить один раз администратором БД)
```sql
CREATE ROLE diary_ro LOGIN PASSWORD '<придумайте-пароль>';
GRANT CONNECT ON DATABASE diary TO diary_ro;
GRANT USAGE ON SCHEMA public TO diary_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO diary_ro;
```

## 2. Подключение MCP-сервера в Cursor
Cursor → Settings → MCP → Add (файл `.cursor/mcp.json`, он в `.gitignore`). Пример для Postgres-сервера:
```json
{
  "mcpServers": {
    "diary-db": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres",
               "postgresql://diary_ro:<пароль>@localhost:5432/diary"]
    }
  }
}
```
Актуальное имя пакета и формат сверьте с документацией выбранного MCP-сервера: они могут отличаться.

## 3. Сценарий проверки
1. Создать запись через приложение: `curl -X POST localhost:5000/api/workouts -H "Content-Type: application/json" -d '{"workout_date":"2026-12-02","exercise":"Жим","sets":3,"reps":8,"weight_kg":50}'` → запомнить `id`.
2. Изменить: `curl -X PUT localhost:5000/api/workouts/<id> -H "Content-Type: application/json" -d '{"reps":10}'`.
3. Перезапустить приложение (и контейнер БД: `docker compose restart db`).
4. В Cursor попросить агента: «через MCP выполни `SELECT * FROM workouts WHERE id = <id>`».
5. Сопоставить поля с ответом API `GET /api/workouts/<id>` и записать результат в REPORT.md (без паролей и строк подключения).
