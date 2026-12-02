import os
from datetime import date

from flask import Flask, jsonify, request, render_template_string

from app.db import DB, migrate

COLS = "id, workout_date, exercise, sets, reps, weight_kg, note"


def _clean(data, partial=False):
    """Возвращает (значения, ошибки). Валидация входных данных."""
    errors, out = {}, {}
    if not isinstance(data, dict):
        return {}, {"body": "ожидается JSON-объект"}

    def need(key):
        if key not in data:
            if not partial:
                errors[key] = "обязательное поле"
            return False
        return True

    if need("workout_date"):
        try:
            out["workout_date"] = date.fromisoformat(str(data["workout_date"])).isoformat()
        except ValueError:
            errors["workout_date"] = "формат YYYY-MM-DD"
    if need("exercise"):
        v = str(data["exercise"]).strip()
        if not 1 <= len(v) <= 100:
            errors["exercise"] = "длина 1–100 символов"
        out["exercise"] = v
    for key, lo, hi in (("sets", 1, 100), ("reps", 1, 1000)):
        if need(key):
            v = data[key]
            if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
                errors[key] = f"целое число {lo}–{hi}"
            out[key] = v
    if "weight_kg" in data:
        v = data["weight_kg"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1000:
            errors["weight_kg"] = "число 0–1000"
        out["weight_kg"] = v
    elif not partial:
        out["weight_kg"] = 0
    if "note" in data:
        v = str(data["note"])
        if len(v) > 500:
            errors["note"] = "не длиннее 500 символов"
        out["note"] = v
    elif not partial:
        out["note"] = ""
    return out, errors


def _fmt(row):
    row["workout_date"] = str(row["workout_date"])
    row["weight_kg"] = float(row["weight_kg"])
    return row


PAGE = """<!doctype html><meta charset=utf-8><title>Дневник тренировок</title>
<style>body{font:16px system-ui;max-width:760px;margin:2rem auto;padding:0 1rem}
input{margin:.2rem}td,th{padding:.3rem .6rem;border-bottom:1px solid #ccc;text-align:left}
#err{color:#b00}</style>
<h1>Дневник тренировок</h1>
<form id=f>
<input name=workout_date type=date required>
<input name=exercise placeholder="Упражнение" required>
<input name=sets type=number placeholder="Подходы" min=1 required>
<input name=reps type=number placeholder="Повторы" min=1 required>
<input name=weight_kg type=number step=0.5 min=0 placeholder="Вес, кг">
<button>Добавить</button></form><p id=err></p>
<table><thead><tr><th>ID<th>Дата<th>Упражнение<th>Подх.<th>Повт.<th>Вес<th></thead><tbody id=t></tbody></table>
<script>
const t=document.getElementById('t'),err=document.getElementById('err');
async function load(){const r=await (await fetch('/api/workouts')).json();
t.innerHTML=r.map(w=>`<tr><td>${w.id}<td>${w.workout_date}<td>${w.exercise.replace(/</g,'&lt;')}<td>${w.sets}<td>${w.reps}<td>${w.weight_kg}
<td><button onclick="del(${w.id})">✕</button>`).join('')}
async function del(id){await fetch('/api/workouts/'+id,{method:'DELETE'});load()}
document.getElementById('f').onsubmit=async e=>{e.preventDefault();
const d=Object.fromEntries(new FormData(e.target));
for(const k of ['sets','reps'])d[k]=parseInt(d[k]);
d.weight_kg=d.weight_kg===''?0:parseFloat(d.weight_kg);
const r=await fetch('/api/workouts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
err.textContent=r.ok?'':JSON.stringify((await r.json()).errors);if(r.ok){e.target.reset();load()}};
load();
</script>"""


def create_app(database_url=None):
    app = Flask(__name__)
    db = DB(database_url or os.environ["DATABASE_URL"])
    migrate(db)
    app.config["DB"] = db

    @app.get("/")
    def index():
        return render_template_string(PAGE)

    @app.get("/health")
    def health():
        db.execute("SELECT 1")
        return {"status": "ok"}

    @app.get("/api/workouts")
    def list_():
        rows = db.all(f"SELECT {COLS} FROM workouts ORDER BY workout_date DESC, id DESC")
        return jsonify([_fmt(r) for r in rows])

    @app.post("/api/workouts")
    def create():
        data, errors = _clean(request.get_json(silent=True))
        if errors:
            return jsonify(errors=errors), 400
        row = db.one(
            f"INSERT INTO workouts (workout_date, exercise, sets, reps, weight_kg, note) "
            f"VALUES (?, ?, ?, ?, ?, ?) RETURNING {COLS}",
            (data["workout_date"], data["exercise"], data["sets"], data["reps"],
             data["weight_kg"], data["note"]),
        )
        return jsonify(_fmt(row)), 201

    @app.get("/api/workouts/<int:wid>")
    def get(wid):
        row = db.one(f"SELECT {COLS} FROM workouts WHERE id = ?", (wid,))
        if not row:
            return jsonify(errors={"id": "не найдено"}), 404
        return jsonify(_fmt(row))

    @app.put("/api/workouts/<int:wid>")
    def update(wid):
        data, errors = _clean(request.get_json(silent=True), partial=True)
        if not errors and not data:
            errors = {"body": "нет полей для изменения"}
        if errors:
            return jsonify(errors=errors), 400
        sets = ", ".join(f"{k} = ?" for k in data)
        row = db.one(
            f"UPDATE workouts SET {sets} WHERE id = ? RETURNING {COLS}",
            (*data.values(), wid),
        )
        if not row:
            return jsonify(errors={"id": "не найдено"}), 404
        return jsonify(_fmt(row))

    @app.delete("/api/workouts/<int:wid>")
    def delete(wid):
        row = db.one("DELETE FROM workouts WHERE id = ? RETURNING id", (wid,))
        if not row:
            return jsonify(errors={"id": "не найдено"}), 404
        return "", 204

    return app
