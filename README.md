# Clinical Dosimetry Analysis: Cumulative Patient Dose from Diagnostic Imaging

A small, reproducible simulation of a hospital dose registry for radiography, mammography and CT, built to study **cumulative effective dose** in patients who undergo repeated imaging.

The project generates a synthetic SQLite registry from published reference values and then answers the questions a radiation protection program would ask of real dose-tracking data:

- What dose does each type of exam deliver, and does the simulation match the literature?
- How is cumulative effective dose distributed across a patient population over one year?
- Which patients reach **100 mSv or more**, the threshold used in studies of recurrent imaging?
- Which exams dominate the collective dose?

All data are simulated. No real patient information is used.

![Distribution of cumulative effective dose](docs/ced_histogram.png)

---

## Physics model

### Dose quantities

| Modality | Quantity simulated | How effective dose is obtained |
|---|---|---|
| Radiography (DX) | Effective dose *E* (mSv) | Log-normal around the typical value for the exam |
| Mammography (MG) | Effective dose *E* (mSv) | Log-normal around the typical value |
| CT | CTDI<sub>vol</sub> (mGy) and scan length *L* (cm) | DLP = CTDI<sub>vol</sub> × *L*, then *E* = *k* × DLP |

For CT the registry stores the quantities a scanner actually reports (CTDI<sub>vol</sub> and DLP), and effective dose is **derived** from them with region-specific conversion coefficients:

| CT region | *k* (mSv · mGy⁻¹ · cm⁻¹) |
|---|---|
| Head | 0.0021 |
| Chest | 0.014 |
| Abdomen-pelvis | 0.015 |

Adult coefficients from AAPM Report No. 96 (2008).

Log-normal distributions are used because dose values in clinical surveys are right-skewed, reflecting variation in patient size, protocol and technique.

### Validation against published values

The analysis checks that the simulated median effective dose for each exam matches the typical value reported in the literature (Mettler et al., 2008). For CT this is a genuine test, because *E* is not sampled directly: it follows from the CTDI<sub>vol</sub>, scan length and *k* model.

| Exam | Simulated median *E* (mSv) | Published typical *E* (mSv) |
|---|---|---|
| Chest radiograph (PA + lateral) | 0.10 | 0.1 |
| Screening mammography | 0.41 | 0.4 |
| Abdominal radiograph | 0.68 | 0.7 |
| Head CT | 2.06 | 2 |
| Chest CT | 6.85 | 7 |
| Abdomen-pelvis CT | 9.96 | 10 |

### Population model

- 2,000 adult patients, one calendar year (2025).
- Most patients ("routine") have 1 to 5 exams, mostly radiography.
- About 1% ("recurrent", e.g. oncology follow-up) have 12 to 30 exams, mostly chest and abdominal CT. This small share reflects dose-tracking surveys, in which only a small fraction of patients reach very high cumulative doses.
- Each exam is assigned to a unit of the matching modality (a CT exam is never recorded on a mammography unit).

All parameters can be set from the command line, and a fixed random seed makes every run reproducible.

### The 100 mSv threshold

ICRP sets **no dose limits for medical exposure of patients**: justification and optimization apply instead. Dose limits such as 20 mSv/year (occupational) and 1 mSv/year (public) do not apply to patients.

The 100 mSv value used here is a **review flag**, not a limit. It is the cumulative effective dose threshold adopted in recent studies of patients undergoing recurrent CT (Rehani et al., 2020), where it identifies a small group whose imaging history warrants closer attention.

---

## Results (seed 42)

- 2,000 patients, 6,371 exams.
- Median cumulative effective dose: **2.8 mSv** per patient per year.
- **18 patients (0.9%)** reached 100 mSv or more, all of them in the recurrent-imaging group, with 13 to 25 CT exams each.
- CT accounts for about **93% of the collective dose** while making up about a third of all exams (chest CT 41%, abdomen-pelvis CT 37%, head CT 15%).

This mirrors what dose-tracking studies report: cumulative dose is concentrated in a small number of patients, and CT is the dominant contributor.

---

## Database schema

```
patients      (patient_id, patient_code, age, sex, clinical_profile)
exams         (exam_id, exam_type, modality, body_region,
               typical_effective_dose_mSv, k_factor_mSv_per_mGycm)
equipment     (equipment_id, modality, model, manufacture_year)
exam_records  (record_id, patient_id, exam_id, equipment_id, exam_date,
               ctdivol_mGy, dlp_mGycm, effective_dose_mSv)
```

Patients are identified only by a pseudonymized code (`P0001`, ...), as data protection rules would require in a real registry.

---

## How to run

Requires Python 3.10 or later.

```bash
git clone https://github.com/willdjr/clinical-dosimetry-analysis.git
cd clinical-dosimetry-analysis
pip install -r requirements.txt

python create_database.py          # builds hospital.db
python data_analysis.py            # prints the analysis, saves figures to output/
```

Useful options:

```bash
python create_database.py --patients 5000 --recurrent-fraction 0.02 --seed 7
python data_analysis.py --show     # also opens the figures on screen
```

Outputs in `output/`:

- `ced_histogram.png`: distribution of cumulative effective dose, with the 100 mSv line
- `ct_dlp_boxplot.png`: DLP by CT exam type
- `cumulative_dose_per_patient.csv`: one row per patient, with number of exams, number of CT exams and cumulative dose

---

## Limitations

- **Effective dose is a radiation protection quantity, not a measure of individual risk.** It is calculated for a reference person and ignores the patient's age, sex and size, which strongly affect risk (ICRP Publication 103). Summing effective doses is useful for tracking and comparison, not for estimating cancer risk for one person.
- The *k* coefficients are adult population averages and do not account for patient size. Size-specific dose estimates (SSDE, AAPM Report No. 204) would refine the CT doses.
- Mammography dose is usually expressed as mean glandular dose (MGD) rather than effective dose.
- The typical doses come from a 2008 catalog. Modern CT scanners, with iterative reconstruction and automatic exposure control, often deliver lower doses, so the CT values here are best read as conservative.
- The data are synthetic; exam frequencies and the share of recurrent patients are assumptions, not measurements.

---

## Possible extensions

- Compare CTDI<sub>vol</sub> and DLP against **diagnostic reference levels** (DRLs) for each exam, as done in dose audits.
- Add patient size and compute SSDE for CT.
- Estimate organ doses and age- and sex-specific risk instead of effective dose alone.
- Replace the log-normal model with doses calculated by **Monte Carlo** radiation transport.

---

## References

1. Mettler FA Jr, Huda W, Yoshizumi TT, Mahesh M. Effective doses in radiology and diagnostic nuclear medicine: a catalog. *Radiology*. 2008;248(1):254–263.
2. AAPM Report No. 96. The measurement, reporting, and management of radiation dose in CT. American Association of Physicists in Medicine; 2008.
3. Rehani MM, Yang K, Melick ER, et al. Patients undergoing recurrent CT scans: assessing the magnitude. *European Radiology*. 2020;30:1828–1836.
4. ICRP Publication 103. The 2007 Recommendations of the International Commission on Radiological Protection. *Ann ICRP*. 2007;37(2–4).
5. AAPM Report No. 204. Size-specific dose estimates (SSDE) in pediatric and adult body CT examinations. 2011.

---

## Author

**Wildenbergue Jr.**
Undergraduate student in Physics (B.S.)
Interests: medical physics, radiation dosimetry and radiation protection
