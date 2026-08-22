import sqlite3
import random
from datetime import datetime, timedelta

# Create connection
connection = sqlite3.connect("hospital.db")
cursor = connection.cursor()

# Create tables
cursor.execute("""
CREATE TABLE IF NOT EXISTS patients (
    patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    age INTEGER,
    sex TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS exams (
    exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_type TEXT,
    body_region TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS equipment (
    equipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    model TEXT,
    manufacture_year INTEGER
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS exam_records (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    exam_id INTEGER,
    equipment_id INTEGER,
    exam_date TEXT,
    dose_mSv REAL,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (exam_id) REFERENCES exams(exam_id),
    FOREIGN KEY (equipment_id) REFERENCES equipment(equipment_id)
)
""")

# Clear previous data (avoids duplication on re-run)
cursor.execute("DELETE FROM exam_records")
cursor.execute("DELETE FROM patients")
cursor.execute("DELETE FROM exams")
cursor.execute("DELETE FROM equipment")

# Insert fixed data
cursor.executemany("""
INSERT INTO patients (name, age, sex)
VALUES (?, ?, ?)
""", [
    ("Ana Silva", 34, "F"),
    ("Carlos Souza", 52, "M"),
    ("Mariana Lima", 28, "F"),
    ("Joao Pereira", 45, "M")
])

cursor.executemany("""
INSERT INTO exams (exam_type, body_region)
VALUES (?, ?)
""", [
    ("X-Ray", "Chest"),
    ("CT Scan", "Skull"),
    ("Mammography", "Breast"),
    ("X-Ray", "Abdomen")
])

cursor.executemany("""
INSERT INTO equipment (model, manufacture_year)
VALUES (?, ?)
""", [
    ("Siemens AX-200", 2018),
    ("GE Revolution CT", 2020),
    ("Philips MammoPlus", 2019)
])

# -------- AUTOMATIC GENERATION --------
records = []
for _ in range(300):
    patient_id = random.randint(1, 4)
    exam_id = random.randint(1, 4)
    equipment_id = random.randint(1, 3)

    start_date = datetime(2025, 1, 1)
    random_days = random.randint(0, 364)
    exam_date = start_date + timedelta(days=random_days)

    if exam_id in [1, 4]:
        dose = round(random.uniform(0.1, 0.3), 2)
    elif exam_id == 2:
        dose = round(random.uniform(2.0, 7.0), 2)
    else:
        dose = round(random.uniform(0.3, 0.7), 2)

    records.append((
        patient_id,
        exam_id,
        equipment_id,
        exam_date.strftime("%Y-%m-%d"),
        dose
    ))

cursor.executemany("""
INSERT INTO exam_records
(patient_id, exam_id, equipment_id, exam_date, dose_mSv)
VALUES (?, ?, ?, ?, ?)
""", records)

connection.commit()
connection.close()

print("Database created and populated successfully.")
