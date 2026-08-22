# Diagnostic Imaging Dosimetry: A Radiation Dose Simulation and Analysis Study

## Overview

This project simulates a hospital database to analyze the radiation dose received by patients undergoing diagnostic imaging exams (e.g., X-ray, CT).

The goal is to apply relational data modeling and quantitative analysis to a core problem in medical physics and radiation protection:

- Relational modeling of clinical and dosimetric data
- Querying and integrating patient, exam, and equipment records
- Aggregation and descriptive statistics of absorbed dose
- Application of a radiation protection threshold (risk classification)
- Visualization of dose distribution and accumulation

---

## Database Structure

The database consists of four relational tables:

- `patients`
- `exams`
- `equipment`
- `exam_records`

The `exam_records` table integrates the others through foreign keys, linking each patient to the exams performed, the equipment used, and the resulting dose.

Data is automatically simulated for the year 2025.

---

## Technologies Used

- Python 3
- SQLite
- Pandas
- Matplotlib

---

## How to Run

1. Clone the repository:

```
git clone <repository-link>
```

2. Create the database:

```
python create_database.py
```

3. Run the analysis:

```
python analyze_data.py
```

The script outputs:

- Statistical summary of doses
- Annual risk classification per patient
- Chart of accumulated annual dose

---

## Radiation Protection Threshold

A hypothetical annual reference level of 100 mSv was defined, consistent with the kind of dose-limit reasoning used in radiation protection.

Patients above this value are classified as:

**ABOVE THRESHOLD**

Remaining patients:

**WITHIN THRESHOLD**

In the chart, patients above the threshold are highlighted in red.

---

## Results

The analysis allows identification of:

- Patients with the highest accumulated dose
- The impact of higher-intensity exams (e.g., CT scans) on cumulative dose
- The statistical distribution of doses across the simulated population

---

## Research Objective

This project was developed to explore, from a medical physics perspective:

- Quantitative reasoning applied to radiation dosimetry in a clinical setting
- Relational modeling of dose and exam data as a foundation for larger dosimetry datasets
- Integration of SQL and Python for dose tracking and radiation protection analysis
- A first step toward research in medical physics and dosimetry

---

## Author

Wildenbergue Jr.
Undergraduate Student in Physics (B.S.)
Focus: Medical Physics, Computational Dosimetry & Radiation Protection
