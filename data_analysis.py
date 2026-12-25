"""
Analyses the simulated dose registry created by create_database.py.

1. Per-exam dose statistics (median and interquartile range), with CTDIvol
   and DLP for CT, checked against the typical values used as input.
2. Cumulative effective dose (CED) per patient over one year.
3. Flag of patients with CED >= 100 mSv, the threshold used in studies of
   recurrent imaging (Rehani et al., Eur Radiol 2020). This is a flag for
   review, not a dose limit: ICRP sets no dose limits for medical exposure
   of patients.
4. Contribution of each exam type to the collective dose.

Figures are saved in the output/ folder.
"""

import argparse
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CED_THRESHOLD_mSv = 100.0


def load_data(db_path):
    query = """
    SELECT
        r.record_id,
        p.patient_code,
        p.age,
        p.sex,
        p.clinical_profile,
        e.exam_type,
        e.modality,
        e.typical_effective_dose_mSv,
        q.model AS equipment_model,
        r.exam_date,
        r.ctdivol_mGy,
        r.dlp_mGycm,
        r.effective_dose_mSv
    FROM exam_records r
    JOIN patients  p ON r.patient_id   = p.patient_id
    JOIN exams     e ON r.exam_id      = e.exam_id
    JOIN equipment q ON r.equipment_id = q.equipment_id
    """
    with sqlite3.connect(db_path) as connection:
        df = pd.read_sql_query(query, connection, parse_dates=["exam_date"])
    return df


def q1(series):
    return series.quantile(0.25)


def q3(series):
    return series.quantile(0.75)


def dose_by_exam(df):
    """Median and IQR of E per exam type, plus CTDIvol and DLP for CT."""
    table = df.groupby("exam_type").agg(
        n=("record_id", "count"),
        E_median_mSv=("effective_dose_mSv", "median"),
        E_q1_mSv=("effective_dose_mSv", q1),
        E_q3_mSv=("effective_dose_mSv", q3),
        CTDIvol_median_mGy=("ctdivol_mGy", "median"),
        DLP_median_mGycm=("dlp_mGycm", "median"),
    )
    return table.round(3).sort_values("E_median_mSv")


def cumulative_dose(df, year):
    """Cumulative effective dose per patient in the given calendar year."""
    one_year = df[df["exam_date"].dt.year == year]
    ced = one_year.groupby(["patient_code", "clinical_profile"]).agg(
        n_exams=("record_id", "count"),
        n_ct=("modality", lambda m: (m == "CT").sum()),
        ced_mSv=("effective_dose_mSv", "sum"),
    ).reset_index()
    ced["flag"] = ced["ced_mSv"].apply(
        lambda d: "CED >= 100 mSv" if d >= CED_THRESHOLD_mSv else "")
    return ced.sort_values("ced_mSv", ascending=False)


def collective_dose_by_exam(df):
    """Share of the collective effective dose (person-mSv) per exam type."""
    share = df.groupby("exam_type")["effective_dose_mSv"].sum()
    return (100 * share / share.sum()).round(1).sort_values(ascending=False)


def plot_ced_histogram(ced, out_dir):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(ced["ced_mSv"], bins=40, color="tab:blue", edgecolor="white")
    ax.axvline(CED_THRESHOLD_mSv, color="tab:red", linestyle="--",
               label=f"{CED_THRESHOLD_mSv:.0f} mSv review threshold")
    ax.set_yscale("log")
    ax.set_xlabel("Cumulative effective dose in one year (mSv)")
    ax.set_ylabel("Number of patients (log scale)")
    ax.set_title("Distribution of cumulative effective dose")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "ced_histogram.png", dpi=150)
    return fig


def plot_dlp_by_region(df, out_dir):
    ct = df[df["modality"] == "CT"]
    exam_types = sorted(ct["exam_type"].unique())
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.boxplot([ct.loc[ct["exam_type"] == t, "dlp_mGycm"] for t in exam_types],
               tick_labels=exam_types)
    ax.set_ylabel("DLP (mGy.cm)")
    ax.set_title("CT dose-length product by exam")
    fig.tight_layout()
    fig.savefig(out_dir / "ct_dlp_boxplot.png", dpi=150)
    return fig


def main():
    parser = argparse.ArgumentParser(
        description="Analyse the simulated imaging dose registry.")
    parser.add_argument("--db", default="hospital.db")
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--show", action="store_true",
                        help="also open the figures on screen")
    args = parser.parse_args()

    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)
    pd.set_option("display.width", 120)

    df = load_data(args.db)

    print("\n1) Effective dose per exam (mSv), with CT scanner quantities")
    table = dose_by_exam(df)
    print(table.to_string())

    print("\n   Check: simulated median E vs published typical E (mSv)")
    check = df.groupby("exam_type").agg(
        simulated=("effective_dose_mSv", "median"),
        typical=("typical_effective_dose_mSv", "first"),
    ).round(3)
    print(check.to_string())

    ced = cumulative_dose(df, args.year)
    flagged = ced[ced["ced_mSv"] >= CED_THRESHOLD_mSv]
    print(f"\n2) Cumulative effective dose in {args.year}: "
          f"{len(ced)} patients, median {ced['ced_mSv'].median():.2f} mSv")
    print(f"\n3) Patients with CED >= {CED_THRESHOLD_mSv:.0f} mSv: "
          f"{len(flagged)} ({100 * len(flagged) / len(ced):.1f}%)")
    print(flagged.round(1).to_string(index=False))

    print("\n4) Share of collective dose by exam type (%)")
    print(collective_dose_by_exam(df).to_string())

    ced.round(3).to_csv(out_dir / "cumulative_dose_per_patient.csv", index=False)
    plot_ced_histogram(ced, out_dir)
    plot_dlp_by_region(df, out_dir)
    print(f"\nFigures and CSV saved in {out_dir}/")
    if args.show:
        plt.show()


if __name__ == "__main__":
    main()
