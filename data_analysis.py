import sqlite3
import pandas as pd
import matplotlib.pyplot as plt


def connect_database(db_path="hospital.db"):
    return sqlite3.connect(db_path)


def load_data(connection):
    query = """
    SELECT 
        p.name,
        p.age,
        p.sex,
        e.exam_type,
        e.body_region,
        r.exam_date,
        r.dose_mSv
    FROM exam_records r
    JOIN patients p ON r.patient_id = p.patient_id
    JOIN exams e ON r.exam_id = e.exam_id
    """
    return pd.read_sql_query(query, connection)


def statistical_summary(df):
    print("\nStatistical summary of dose (mSv):")
    print(df["dose_mSv"].describe())


def calculate_cumulative_dose(df):
    total_dose = df.groupby("name")["dose_mSv"].sum().reset_index()
    return total_dose.sort_values(by="dose_mSv", ascending=False)


def classify_risk(dose_df, annual_limit=100):
    result_df = dose_df.copy()
    result_df["risk"] = result_df["dose_mSv"].apply(
        lambda x: "ABOVE THRESHOLD" if x > annual_limit else "WITHIN THRESHOLD"
    )
    return result_df


def generate_chart(dose_df, annual_limit=100):
    sorted_df = dose_df.sort_values(by="dose_mSv", ascending=False)
    colors = [
        "red" if dose > annual_limit else "blue"
        for dose in sorted_df["dose_mSv"]
    ]
    plt.figure()
    plt.bar(sorted_df["name"], sorted_df["dose_mSv"], color=colors)
    plt.xticks(rotation=45)
    plt.title("Annual Cumulative Dose per Patient (mSv)")
    plt.xlabel("Patient")
    plt.ylabel("Total Dose (mSv)")
    plt.tight_layout()
    plt.show()


def main():
    connection = connect_database()
    df = load_data(connection)
    statistical_summary(df)
    total_dose = calculate_cumulative_dose(df)
    classified_dose = classify_risk(total_dose)
    print("\nAnnual risk classification:")
    print(classified_dose)
    generate_chart(classified_dose)
    connection.close()


if __name__ == "__main__":
    main()
