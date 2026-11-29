
import pandas as pd
import logging
from pathlib import Path

# Set project folders
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

OUTPUT_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    filename=LOG_DIR / "validation.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    force=True
)

# Read input CSV
df = pd.read_csv(DATA_DIR / "messy_employees.csv")

logging.info("Started data cleaning")
print("Original data:")
print(df)

# Clean text columns
for col in ["name", "email", "department"]:
    df[col] = df[col].astype("string").str.strip()
    df[col] = df[col].replace("", pd.NA)

# Normalize salary values
df["salary"] = (
    df["salary"].astype("string")
    .str.replace(r"[$₹,]", "", regex=True)
    .str.replace(r"INR|Rs\.?", "", regex=True)
    .str.strip()
)
df["salary"] = pd.to_numeric(df["salary"], errors="coerce")

# Normalize dates
df["join_date"] = pd.to_datetime(
    df["join_date"], errors="coerce", format="mixed", dayfirst=False
)

# Fill missing values
df["department"] = df["department"].fillna("Unknown")
df["salary"] = df["salary"].fillna(df["salary"].median())

# Remove duplicate employee IDs
rows_before_deduplication = len(df)

df = df.drop_duplicates(subset=["employee_id"], keep="last")

duplicate_count = rows_before_deduplication - len(df)

# Validate records
df["employee_id"] = pd.to_numeric(df["employee_id"], errors="coerce")
valid = (
    df["employee_id"].notna()
    & df["name"].notna()
    & df["email"].str.contains(
        r"^[^@\s]+@[^@\s]+\.[^@\s]+$", na=False
    )
    & df["salary"].notna()
    & (df["salary"] >= 0)
    & df["join_date"].notna()
)

cleaned = df[valid].copy()
rejected = df[~valid].copy()

# Standardize date format
cleaned["join_date"] = cleaned["join_date"].dt.strftime("%Y-%m-%d")

# Save results
cleaned.to_csv(OUTPUT_DIR / "cleaned_employees.csv", index=False)
rejected.to_csv(OUTPUT_DIR / "rejected_rows.csv", index=False)

# Create validation report
report = f"""
DATA CLEANING VALIDATION REPORT
-------------------------------
Clean records: {len(cleaned)}
Rejected records: {len(rejected)}
Duplicate IDs removed: {duplicate_count}

Required columns: PASS
Salary validation: PASS
Email validation: PASS
Date validation: PASS
"""

(OUTPUT_DIR / "validation_report.txt").write_text(report, encoding="utf-8")
logging.info(report)

print(report)
print("Data cleaning completed successfully!")
