"""
Builds a simulated hospital dose registry (SQLite) for diagnostic imaging.

Physics choices (see README for references):
- Radiography and mammography: the effective dose E (mSv) is drawn from a
  log-normal distribution centred on the typical value for each exam
  (Mettler et al., Radiology 2008).
- CT: the scanner-reported quantities are simulated first (CTDIvol in mGy and
  scan length in cm, so DLP = CTDIvol x length in mGy.cm), and E is then
  estimated as E = k x DLP, with region-specific k coefficients
  (AAPM Report 96, 2008).
- Most patients have a few routine exams per year; a small "recurrent imaging"
  group (e.g. oncology follow-up) gets frequent CT, which is the population
  where cumulative doses of 100 mSv or more are reported in the literature.
"""

import argparse
import math
import random
import sqlite3
from datetime import date, timedelta

# exam_type, modality, body_region, typical E (mSv), k (mSv per mGy.cm),
# typical CTDIvol (mGy), typical scan length (cm).
# For CT the typical E is NOT used to simulate: it is kept only to check
# that k x DLP lands near the published value.
EXAMS = [
    ("Chest radiograph (PA+LAT)", "DX", "Chest", 0.1, None, None, None),
    ("Abdominal radiograph", "DX", "Abdomen", 0.7, None, None, None),
    ("Screening mammography", "MG", "Breast", 0.4, None, None, None),
    ("Head CT", "CT", "Head", 2.0, 0.0021, 55.0, 18.0),
    ("Chest CT", "CT", "Chest", 7.0, 0.014, 14.0, 35.0),
    ("Abdomen-pelvis CT", "CT", "Abdomen-pelvis", 10.0, 0.015, 15.0, 45.0),
]

EQUIPMENT = [
    ("DX", "Siemens Ysio Max", 2018),
    ("DX", "Philips DigitalDiagnost C90", 2021),
    ("MG", "Hologic Selenia Dimensions", 2019),
    ("CT", "GE Revolution CT", 2020),
    ("CT", "Siemens SOMATOM go.Top", 2022),
]

# Relative frequency of each exam (same order as EXAMS)
ROUTINE_WEIGHTS = [40, 10, 20, 15, 10, 5]    # mostly radiography
RECURRENT_WEIGHTS = [10, 5, 0, 15, 35, 35]   # mostly chest/abdomen CT


def lognormal(median, sigma=0.35):
    """Log-normal value with the given median (spread of about +/-35%)."""
    return random.lognormvariate(math.log(median), sigma)


def create_tables(cursor):
    cursor.executescript("""
    DROP TABLE IF EXISTS exam_records;
    DROP TABLE IF EXISTS patients;
    DROP TABLE IF EXISTS exams;
    DROP TABLE IF EXISTS equipment;

    CREATE TABLE patients (
        patient_id INTEGER PRIMARY KEY,
        patient_code TEXT UNIQUE,      -- pseudonymized code, no names
        age INTEGER,
        sex TEXT,
        clinical_profile TEXT          -- 'routine' or 'recurrent'
    );

    CREATE TABLE exams (
        exam_id INTEGER PRIMARY KEY,
        exam_type TEXT,
        modality TEXT,                 -- DICOM modality: DX, MG, CT
        body_region TEXT,
        typical_effective_dose_mSv REAL,
        k_factor_mSv_per_mGycm REAL    -- CT only
    );

    CREATE TABLE equipment (
        equipment_id INTEGER PRIMARY KEY,
        modality TEXT,
        model TEXT,
        manufacture_year INTEGER
    );

    CREATE TABLE exam_records (
        record_id INTEGER PRIMARY KEY,
        patient_id INTEGER REFERENCES patients(patient_id),
        exam_id INTEGER REFERENCES exams(exam_id),
        equipment_id INTEGER REFERENCES equipment(equipment_id),
        exam_date TEXT,
        ctdivol_mGy REAL,              -- CT only
        dlp_mGycm REAL,                -- CT only
        effective_dose_mSv REAL
    );
    """)


def simulate_dose(exam):
    """Returns (CTDIvol, DLP, E) for one exam. CTDIvol and DLP are None
    outside CT."""
    _, modality, _, typical_e, k, typical_ctdi, typical_length = exam
    if modality != "CT":
        return None, None, round(lognormal(typical_e), 3)
    ctdivol = lognormal(typical_ctdi, sigma=0.3)
    length = max(5.0, random.gauss(typical_length, 0.1 * typical_length))
    dlp = ctdivol * length
    effective_dose = k * dlp
    return round(ctdivol, 1), round(dlp, 1), round(effective_dose, 3)


def main():
    parser = argparse.ArgumentParser(
        description="Create a simulated diagnostic imaging dose registry.")
    parser.add_argument("--db", default="hospital.db")
    parser.add_argument("--patients", type=int, default=2000)
    parser.add_argument("--recurrent-fraction", type=float, default=0.01)
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--seed", type=int, default=42,
                        help="random seed, so results are reproducible")
    args = parser.parse_args()

    random.seed(args.seed)
    connection = sqlite3.connect(args.db)
    cursor = connection.cursor()
    create_tables(cursor)

    cursor.executemany(
        "INSERT INTO exams (exam_type, modality, body_region, "
        "typical_effective_dose_mSv, k_factor_mSv_per_mGycm) "
        "VALUES (?, ?, ?, ?, ?)",
        [exam[:5] for exam in EXAMS],
    )
    cursor.executemany(
        "INSERT INTO equipment (modality, model, manufacture_year) "
        "VALUES (?, ?, ?)",
        EQUIPMENT,
    )

    # Equipment ids grouped by modality, so a CT exam is never "done"
    # on a mammography unit.
    equipment_by_modality = {}
    for equipment_id, (modality, _, _) in enumerate(EQUIPMENT, start=1):
        equipment_by_modality.setdefault(modality, []).append(equipment_id)

    first_day = date(args.year, 1, 1)
    days_in_year = (date(args.year + 1, 1, 1) - first_day).days
    records = []

    for patient_id in range(1, args.patients + 1):
        recurrent = random.random() < args.recurrent_fraction
        profile = "recurrent" if recurrent else "routine"
        age = random.randint(18, 90)
        sex = random.choice(["F", "M"])
        cursor.execute(
            "INSERT INTO patients VALUES (?, ?, ?, ?, ?)",
            (patient_id, f"P{patient_id:04d}", age, sex, profile),
        )

        n_exams = random.randint(12, 30) if recurrent else random.randint(1, 5)
        weights = RECURRENT_WEIGHTS if recurrent else ROUTINE_WEIGHTS
        for _ in range(n_exams):
            exam_index = random.choices(range(len(EXAMS)), weights=weights)[0]
            if EXAMS[exam_index][1] == "MG" and sex == "M":
                exam_index = 0   # no screening mammography in men
            exam = EXAMS[exam_index]
            ctdivol, dlp, effective_dose = simulate_dose(exam)
            exam_date = first_day + timedelta(days=random.randrange(days_in_year))
            records.append((
                patient_id,
                exam_index + 1,
                random.choice(equipment_by_modality[exam[1]]),
                exam_date.isoformat(),
                ctdivol,
                dlp,
                effective_dose,
            ))

    cursor.executemany(
        "INSERT INTO exam_records (patient_id, exam_id, equipment_id, "
        "exam_date, ctdivol_mGy, dlp_mGycm, effective_dose_mSv) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        records,
    )
    connection.commit()
    connection.close()
    print(f"{args.db}: {args.patients} patients, {len(records)} exams "
          f"(year {args.year}, seed {args.seed}).")


if __name__ == "__main__":
    main()
