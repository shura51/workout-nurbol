# Дневник тренировок

Учебный MVP: Flask + PostgreSQL. План и критерии приёмки — в [PLAN.md](PLAN.md).

## Запуск локально
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # затем при необходимости поправьте
docker compose up -d db                                # PostgreSQL на localhost:5432
export DATABASE_URL=postgresql://diary:diary@localhost:5432/diary   # Windows PowerShell: $env:DATABASE_URL="..."
python -m app.migrate                                  # применить миграции
flask --app "app.main:create_app" run                  # http://127.0.0.1:5000
```

## Тесты
```bash
python -m unittest discover -s tests -v                # используют временную SQLite, PostgreSQL не нужен
```

## Миграции
SQL-файлы в `migrations/postgres/` и `migrations/sqlite/`, применяются по порядку командой `python -m app.migrate`; применённые записываются в таблицу `schema_migrations`. Новая миграция = новый файл `000N_*.sql` в обеих папках.

## API
| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/workouts` | список |
| POST | `/api/workouts` | создать: `workout_date` (YYYY-MM-DD), `exercise`, `sets` (1–100), `reps` (1–1000), `weight_kg` (0–1000, необяз.), `note` (необяз.) |
| GET | `/api/workouts/<id>` | одна запись |
| PUT | `/api/workouts/<id>` | изменить часть полей |
| DELETE | `/api/workouts/<id>` | удалить |
| GET | `/health` | проверка живости |

## Деплой (Render, пример)
1. Создайте PostgreSQL (учебную, отдельную от локальной) и Web Service из репозитория.
2. Build: `pip install -r requirements.txt`; Start: содержимое `Procfile` (после `web:`).
3. Переменная `DATABASE_URL` — строка подключения учебной БД (только в настройках хостинга, не в коде).

## Секреты
`.env` в `.gitignore`; в репозитории только `.env.example`.
