import os
import sys
from pathlib import Path

import pymysql
from dotenv import load_dotenv

load_dotenv()

CSV_DIR = Path("data")
REQUIRED_FILES = [
    "users.csv",
    "vehicles.csv",
    "rides.csv",
    "payments.csv",
    "ratings.csv",
]


def main():
    missing_env = [
        name for name in ["HOST", "USER", "PASSWORD", "DATABASE"]
        if not os.getenv(name)
    ]
    if missing_env:
        print("Pre-flight failed: missing environment variables:", ", ".join(missing_env))
        sys.exit(1)

    print("Checking database connection...")
    try:
        conn = pymysql.connect(
            host=os.getenv("HOST"),
            port=int(os.getenv("PORT", "3306")),
            user=os.getenv("USER"),
            password=os.getenv("PASSWORD"),
            database=os.getenv("DATABASE"),
            connect_timeout=5,
        )
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            if result != (1,):
                raise RuntimeError(f"Unexpected ping result: {result}")
        print("Database connection OK")
    except Exception as exc:
        print(f"Pre-flight failed: database connection error -> {exc}")
        sys.exit(1)
    finally:
        if "conn" in locals():
            conn.close()

    print("Checking CSV files...")
    missing_files = [name for name in REQUIRED_FILES if not (CSV_DIR / name).exists()]
    if missing_files:
        print("Pre-flight failed: missing CSV files:", ", ".join(missing_files))
        sys.exit(1)

    print("All CSV files found")
    print("Pre-flight checks passed")


if __name__ == "__main__":
    main()
