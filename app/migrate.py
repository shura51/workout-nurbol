import os
from app.db import DB, migrate

if __name__ == "__main__":
    db = DB(os.environ["DATABASE_URL"])
    print("applied:", migrate(db) or "nothing to apply")
