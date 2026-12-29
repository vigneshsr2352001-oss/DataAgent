import csv
import os

import pymysql
from dotenv import load_dotenv

load_dotenv()

if "PORT" not in os.environ:
    os.environ["PORT"] = "3306"

DB_CONFIG = {
    "host": os.environ["HOST"],
    "port": int(os.environ.get("PORT", 3306)),
    "user": os.environ["USER"],
    "password": os.environ["PASSWORD"],
    "database": os.environ["DATABASE"],
    "local_infile": True,
}
CSV_DIR = "data"


def normalize_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value == "":
            return None
        if value.lower() in {"true", "false"}:
            return 1 if value.lower() == "true" else 0
        if value.lower() in {"null", "none"}:
            return None
    return value


def create_tables(cursor):
    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INT PRIMARY KEY,
            first_name VARCHAR(100) NOT NULL,
            last_name VARCHAR(100) NOT NULL,
            email VARCHAR(255) NOT NULL UNIQUE,
            phone VARCHAR(50),
            city VARCHAR(100),
            province VARCHAR(50),
            user_type VARCHAR(20) NOT NULL,
            signup_date DATE,
            is_active BOOLEAN
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS vehicles (
            vehicle_id INT PRIMARY KEY,
            driver_id INT NOT NULL,
            make VARCHAR(50),
            model VARCHAR(50),
            year INT,
            license_plate VARCHAR(20) UNIQUE,
            color VARCHAR(30),
            is_active BOOLEAN,
            CONSTRAINT fk_vehicle_driver
                FOREIGN KEY (driver_id) REFERENCES users(user_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS rides (
            ride_id INT PRIMARY KEY,
            rider_id INT NOT NULL,
            driver_id INT NOT NULL,
            requested_at DATETIME,
            pickup_time DATETIME,
            dropoff_time DATETIME,
            pickup_latitude DECIMAL(9,6),
            pickup_longitude DECIMAL(9,6),
            dropoff_latitude DECIMAL(9,6),
            dropoff_longitude DECIMAL(9,6),
            distance_km DECIMAL(10,2),
            fare DECIMAL(10,2),
            surge_multiplier DECIMAL(4,2),
            status VARCHAR(30),
            cancellation_reason VARCHAR(100),
            CONSTRAINT fk_ride_rider
                FOREIGN KEY (rider_id) REFERENCES users(user_id),
            CONSTRAINT fk_ride_driver
                FOREIGN KEY (driver_id) REFERENCES users(user_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS payments (
            payment_id INT PRIMARY KEY,
            ride_id INT NOT NULL,
            user_id INT NOT NULL,
            amount DECIMAL(10,2),
            payment_method VARCHAR(50),
            payment_status VARCHAR(30),
            transaction_id VARCHAR(100) UNIQUE,
            payment_time DATETIME,
            CONSTRAINT fk_payment_ride
                FOREIGN KEY (ride_id) REFERENCES rides(ride_id),
            CONSTRAINT fk_payment_user
                FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS ratings (
            rating_id INT PRIMARY KEY,
            ride_id INT NOT NULL,
            rider_id INT NOT NULL,
            driver_id INT NOT NULL,
            rating INT,
            comment TEXT,
            rated_at DATETIME,
            CONSTRAINT fk_rating_ride
                FOREIGN KEY (ride_id) REFERENCES rides(ride_id),
            CONSTRAINT fk_rating_rider
                FOREIGN KEY (rider_id) REFERENCES users(user_id),
            CONSTRAINT fk_rating_driver
                FOREIGN KEY (driver_id) REFERENCES users(user_id),
            CONSTRAINT chk_rating CHECK (rating BETWEEN 1 AND 5)
        )
        """,
    ]

    for statement in statements:
        cursor.execute(statement)

    print("Tables created successfully")


def clear_tables(cursor):
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    for table_name in ["ratings", "payments", "rides", "vehicles", "users"]:
        cursor.execute(f"TRUNCATE TABLE `{table_name}`")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    print("Existing data cleared")


def load_csv(cursor, table_name, csv_file, columns):
    file_path = os.path.join(CSV_DIR, csv_file)
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = []
        for row in reader:
            rows.append([normalize_value(row.get(column)) for column in columns])

    if not rows:
        print(f"No rows found in {csv_file}")
        return

    column_sql = ", ".join(f"`{column}`" for column in columns)
    placeholder_sql = ", ".join(["%s"] * len(columns))
    cursor.executemany(
        f"INSERT INTO `{table_name}` ({column_sql}) VALUES ({placeholder_sql})",
        rows,
    )
    print(f"Loaded {csv_file}")


def verify_counts(cursor):
    tables = ["users", "vehicles", "rides", "payments", "ratings"]
    print("\nRecord counts:")
    print("-" * 40)
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
        count = cursor.fetchone()[0]
        print(f"{table:<15} {count:>10,}")


def main():
    conn = pymysql.connect(**DB_CONFIG)
    conn.autocommit(False)
    cursor = conn.cursor()
    print("Connected to MySQL DB")

    try:
        create_tables(cursor)
        clear_tables(cursor)

        load_csv(
            cursor,
            "users",
            "users.csv",
            [
                "user_id",
                "first_name",
                "last_name",
                "email",
                "phone",
                "city",
                "province",
                "user_type",
                "signup_date",
                "is_active",
            ],
        )

        load_csv(
            cursor,
            "vehicles",
            "vehicles.csv",
            [
                "vehicle_id",
                "driver_id",
                "make",
                "model",
                "year",
                "license_plate",
                "color",
                "is_active",
            ],
        )

        load_csv(
            cursor,
            "rides",
            "rides.csv",
            [
                "ride_id",
                "rider_id",
                "driver_id",
                "requested_at",
                "pickup_time",
                "dropoff_time",
                "pickup_latitude",
                "pickup_longitude",
                "dropoff_latitude",
                "dropoff_longitude",
                "distance_km",
                "fare",
                "surge_multiplier",
                "status",
                "cancellation_reason",
            ],
        )

        load_csv(
            cursor,
            "payments",
            "payments.csv",
            [
                "payment_id",
                "ride_id",
                "user_id",
                "amount",
                "payment_method",
                "payment_status",
                "transaction_id",
                "payment_time",
            ],
        )

        load_csv(
            cursor,
            "ratings",
            "ratings.csv",
            [
                "rating_id",
                "ride_id",
                "rider_id",
                "driver_id",
                "rating",
                "comment",
                "rated_at",
            ],
        )

        verify_counts(cursor)
        conn.commit()
        print("\nData loaded successfully!")
        print("Transaction committed.")
    except Exception as exc:
        conn.rollback()
        raise exc
    finally:
        cursor.close()
        conn.close()
        print("MySQL connection closed.")


if __name__ == "__main__":
    main()
