import csv
from datetime import datetime
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "database" / "app.db"

CSV_SOURCE = Path(r"C:/Users/admin/Downloads/interview_questions_updated.csv")
DATA_COPY = BASE_DIR / "data" / CSV_SOURCE.name


def ensure_questions_table(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            field TEXT NOT NULL,
            question TEXT NOT NULL,
            difficulty TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_questions_unique ON questions(field, question)"
    )
    conn.commit()


def import_csv_to_db(csv_path: Path, conn):
    with csv_path.open(newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        if "question" not in reader.fieldnames or "field" not in reader.fieldnames:
            raise ValueError("CSV must contain at least 'field' and 'question' columns.")

        cur = conn.cursor()
        inserted = 0
        for row in reader:
            question_text = row.get("question", "").strip()
            field_text = row.get("field", "").strip()
            difficulty_text = row.get("difficulty", "").strip() if row.get("difficulty") else None
            if not question_text or not field_text:
                continue
            cur.execute(
                "INSERT INTO questions (field, question, difficulty, created_at) VALUES (?, ?, ?, ?)",
                (field_text, question_text, difficulty_text, datetime.utcnow().isoformat()),
            )
            inserted += 1

        conn.commit()
    return inserted


def copy_csv_to_data(csv_path: Path, dest_path: Path):
    if csv_path.resolve() != dest_path.resolve():
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        dest_path.write_bytes(csv_path.read_bytes())


if __name__ == "__main__":
    if not CSV_SOURCE.exists():
        raise FileNotFoundError(f"CSV source not found: {CSV_SOURCE}")

    copy_csv_to_data(CSV_SOURCE, DATA_COPY)
    conn = sqlite3.connect(DATABASE_PATH)
    ensure_questions_table(conn)
    inserted = import_csv_to_db(DATA_COPY, conn)
    conn.close()

    print(f"Imported {inserted} questions into {DATABASE_PATH}.")
    print(f"Copied CSV to {DATA_COPY}.")
