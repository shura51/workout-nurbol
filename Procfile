web: python -m app.migrate && gunicorn "app.main:create_app()" --bind 0.0.0.0:${PORT:-8000}
