import os
import tempfile
import unittest

from app.main import create_app

GOOD = {"workout_date": "2026-12-01", "exercise": "Присед", "sets": 3, "reps": 10, "weight_kg": 60}


class WorkoutApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.url = f"sqlite:///{self.tmp.name}"
        self.app = create_app(self.url)
        self.c = self.app.test_client()

    def tearDown(self):
        self.app.config["DB"].close()
        os.unlink(self.tmp.name)

    # --- сценарий 1: создание и просмотр
    def test_create_and_view(self):
        r = self.c.post("/api/workouts", json=GOOD)
        self.assertEqual(r.status_code, 201)
        wid = r.get_json()["id"]
        self.assertEqual(self.c.get(f"/api/workouts/{wid}").get_json()["exercise"], "Присед")
        self.assertEqual(len(self.c.get("/api/workouts").get_json()), 1)

    # --- сценарий 2: изменение
    def test_update(self):
        wid = self.c.post("/api/workouts", json=GOOD).get_json()["id"]
        r = self.c.put(f"/api/workouts/{wid}", json={"reps": 12, "weight_kg": 65.5})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["reps"], 12)
        self.assertEqual(r.get_json()["weight_kg"], 65.5)
        self.assertEqual(r.get_json()["exercise"], "Присед")

    # --- сценарий 3: удаление
    def test_delete(self):
        wid = self.c.post("/api/workouts", json=GOOD).get_json()["id"]
        self.assertEqual(self.c.delete(f"/api/workouts/{wid}").status_code, 204)
        self.assertEqual(self.c.get(f"/api/workouts/{wid}").status_code, 404)

    # --- ошибки ввода
    def test_validation_errors(self):
        bad = [
            {},
            {**GOOD, "workout_date": "01.12.2026"},
            {**GOOD, "exercise": "   "},
            {**GOOD, "sets": 0},
            {**GOOD, "reps": "10"},
            {**GOOD, "weight_kg": -5},
            {**GOOD, "note": "x" * 501},
        ]
        for payload in bad:
            r = self.c.post("/api/workouts", json=payload)
            self.assertEqual(r.status_code, 400, payload)
            self.assertIn("errors", r.get_json())
        self.assertEqual(self.c.get("/api/workouts").get_json(), [])

    def test_not_json_and_empty_update(self):
        self.assertEqual(self.c.post("/api/workouts", data="abc").status_code, 400)
        wid = self.c.post("/api/workouts", json=GOOD).get_json()["id"]
        self.assertEqual(self.c.put(f"/api/workouts/{wid}", json={}).status_code, 400)
        self.assertEqual(self.c.put("/api/workouts/999", json={"reps": 5}).status_code, 404)

    # --- сохранение после «перезапуска»
    def test_persists_after_restart(self):
        wid = self.c.post("/api/workouts", json=GOOD).get_json()["id"]
        self.app.config["DB"].close()
        app2 = create_app(self.url)  # новый процесс: миграции не должны применяться повторно
        self.app = app2
        r = app2.test_client().get(f"/api/workouts/{wid}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["sets"], 3)

    def test_health(self):
        self.assertEqual(self.c.get("/health").get_json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
