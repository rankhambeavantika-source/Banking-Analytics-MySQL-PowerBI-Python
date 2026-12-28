"""Bank Loan Portfolio Analysis.

Run:
    python bank_loan_analysis.py [path/to/financial_loan.csv]

Required packages:
    pip install pandas matplotlib openpyxl
"""

import sys
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    import numpy as np
    import openpyxl  # noqa: F401 (needed for the Excel report)
except ImportError as e:
    sys.exit(
        f"[X] Missing package: {e.name}\\n"
        "Run: pip install pandas matplotlib openpyxl"
    )

HERE = Path(__file__).parent
OUT = HERE / "output"

NEEDED = [
    "id", "address_state", "emp_length", "grade", "home_ownership",
    "issue_date", "loan_status", "purpose", "sub_grade", "term",
    "dti", "installment", "int_rate", "loan_amount", "total_payment",
]

# Explicit status groups prevent every unrecognized status being called a good loan.
GOOD_STATUSES = {"fully paid", "current"}
BAD_STATUSES = {"charged off", "default"}


def _to_numeric(series, column_name):
    """Convert numeric columns, accepting values that contain comma separators."""
    cleaned = (
        series.astype("string")
        .str.strip()
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
    )
    result = pd.to_numeric(cleaned, errors="coerce")
    invalid = series.notna() & result.isna()
    if invalid.any():
        examples = series[invalid].astype(str).head(5).tolist()
        raise ValueError(
            f"Column '{column_name}' contains non-numeric values, "
            f"for example: {examples}"
        )
    return result


def _percentage_scale(series):
    """Return values as percentage points whether source values are 0-1 or 0-100."""
    valid = series.dropna()
    if not valid.empty and valid.abs().max() <= 1:
        return series * 100
    return series


def load(path):
    path = Path(path)
    if not path.exists():
        raise ValueError(f"File not found: {path}")

    try:
        df = pd.read_csv(path)
    except pd.errors.EmptyDataError:
        raise ValueError("The CSV file is empty") from None
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="latin-1")

    df.columns = df.columns.astype(str).str.strip().str.lower()

    missing = [column for column in NEEDED if column not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    if df.empty:
        raise ValueError("The CSV has no rows")

    # A loan ID should identify one application. Stop rather than silently
    # inflating funded/received totals if duplicate IDs are present.
    if df["id"].duplicated().any():
        duplicate_count = int(df["id"].duplicated().sum())
        raise ValueError(
            f"Found {duplicate_count} duplicate loan ID rows. "
            "Check the source CSV before running the analysis."
        )

    # Parse common date formats, including dd-mm-yyyy and month-year values.
    raw_dates = df["issue_date"].astype("string").str.strip()
    normalized_dates = raw_dates.str.replace("/", "-", regex=False)
    df["issue_date"] = pd.to_datetime(
        normalized_dates, dayfirst=True, errors="coerce"
    )
    if df["issue_date"].isna().any():
        examples = raw_dates[df["issue_date"].isna()].head(5).tolist()
        raise ValueError(
            "Some issue_date values could not be parsed. "
            f"Examples: {examples}"
        )

    # Convert numeric analysis columns safely.
    numeric_columns = [
        "dti", "installment", "int_rate", "loan_amount", "total_payment"
    ]
    for column in numeric_columns:
        df[column] = _to_numeric(df[column], column)

    # Convert percentage-like columns to percentage points only when needed.
    df["int_rate"] = _percentage_scale(df["int_rate"])
    df["dti"] = _percentage_scale(df["dti"])

    df["loan_status"] = df["loan_status"].astype("string").str.strip()
    status = df["loan_status"].str.casefold()

    df["loan_quality"] = "Other / At Risk"
    df.loc[status.isin(GOOD_STATUSES), "loan_quality"] = "Good Loan"
    df.loc[status.isin(BAD_STATUSES), "loan_quality"] = "Bad Loan"

    df["term"] = df["term"].astype("string").str.strip()
    return df


def summarise(df, by):
    grouped = df.groupby(by, dropna=False).agg(
        applications=("id", "nunique"),
        funded=("loan_amount", "sum"),
        received=("total_payment", "sum"),
        avg_int_rate_pct=("int_rate", "mean"),
        avg_dti_pct=("dti", "mean"),
    )

    grouped.insert(1, "share_pct", grouped["applications"] / len(df) * 100)
    return grouped.round(2)


def kpis(df):
    month = df["issue_date"].dt.to_period("M")
    latest = month.max()

    def calc(data):
        return pd.Series(
            {
                "Applications": data["id"].nunique(),
                "Funded Amount": data["loan_amount"].sum(),
                "Amount Received": data["total_payment"].sum(),
                "Avg Interest Rate %": data["int_rate"].mean(),
                "Avg DTI %": data["dti"].mean(),
            },
            dtype="float64",
        )

    current_data = df[month == latest]
    previous_data = df[month == latest - 1]

    result = pd.DataFrame(
        {
            "total": calc(df),
            "mtd": calc(current_data),
            "previous_month": calc(previous_data),
        }
    )

    # Avoid infinite values when the previous month has zero or missing values.
    denominator = result["previous_month"].replace(0, float("nan"))
    result["mom_pct"] = (result["mtd"] / denominator - 1) * 100
    return result.round(2)


def chart(series, title, name, kind="bar"):
    if series.empty:
        return

    fig, ax = plt.subplots(figsize=(9, 5))
    options = {"marker": "o"} if kind == "line" else {}
    series.plot(kind=kind, ax=ax, title=title, **options)
    ax.set_xlabel("")
    ax.set_ylabel("Applications")
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=120)
    plt.close(fig)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "financial_loan.csv"

    print(">>> Loading data")
    df = load(path)
    print(f"[OK] {len(df):,} rows loaded")

    OUT.mkdir(parents=True, exist_ok=True)

    print(">>> Analysing")
    tables = {"KPIs": kpis(df)}
    month = df["issue_date"].dt.to_period("M").astype(str).rename("month")

    groupings = [
        ("Good_vs_Bad", "loan_quality"),
        ("Loan_Status", "loan_status"),
        ("Monthly", month),
        ("State", "address_state"),
        ("Term", "term"),
        ("Emp_Length", "emp_length"),
        ("Purpose", "purpose"),
        ("Home_Ownership", "home_ownership"),
    ]

    for sheet, by in groupings:
        tables[sheet] = summarise(df, by)
        if sheet == "Monthly":
            tables[sheet] = tables[sheet].sort_index()
        else:
            tables[sheet] = tables[sheet].sort_values(
                "applications", ascending=False
            )

    detail_columns = [
        "id", "purpose", "home_ownership", "grade", "sub_grade",
        "issue_date", "loan_amount", "int_rate", "installment",
        "total_payment",
    ]
    details = df[detail_columns].copy()
    details["issue_date"] = details["issue_date"].dt.date
    details.columns = [
        "loan_id", "purpose", "home_ownership", "grade", "sub_grade",
        "issue_date", "funded_amount", "interest_rate_pct",
        "installment", "amount_received",
    ]

    print(">>> Writing Excel report")
    report_path = OUT / "bank_loan_report.xlsx"
    with pd.ExcelWriter(report_path, engine="openpyxl") as writer:
        for sheet, table in tables.items():
            table.to_excel(writer, sheet_name=sheet)
        details.to_excel(writer, sheet_name="Details", index=False)

    print(">>> Drawing charts")
    chart(tables["Monthly"]["applications"], "Applications by month", "monthly", "line")
    chart(tables["State"]["applications"].head(10), "Top 10 states", "state")
    chart(tables["Term"]["applications"], "Applications by term", "term")
    chart(tables["Emp_Length"]["applications"], "Applications by employment length", "emp_length")
    chart(tables["Purpose"]["applications"], "Applications by purpose", "purpose")
    chart(tables["Home_Ownership"]["applications"], "Applications by home ownership", "home_ownership")
    chart(tables["Good_vs_Bad"]["applications"], "Loan quality classification", "good_vs_bad")

    print("\\n", tables["KPIs"].to_string())
    print(
        "\\n",
        tables["Good_vs_Bad"][
            ["applications", "share_pct", "funded", "received"]
        ].to_string(),
    )
    print(f"\\n[OK] ALL DONE. Files are in: {OUT}")


if __name__ == "__main__":
    try:
        main()
    except PermissionError as error:
        sys.exit(
            f"[X] Cannot write {error.filename}. "
            "Close the report in Excel and run again."
        )
    except Exception as error:
        sys.exit(f"[X] {error}")
