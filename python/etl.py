"""
WHO Global Health Expenditure — ETL Pipeline
Dataset: GHED_data.xlsx (WHO Global Health Expenditure Database)
Source: https://apps.who.int/nha/database
Author: Agasya Sandilya Devarasetty
"""

import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_PATH = os.path.join(BASE_DIR, "data", "GHED_data.xlsx")
DDL_PATH   = os.path.join(BASE_DIR, "sql", "ddl.sql")


# ── DB Connection ──────────────────────────────────────────────────────────
def get_engine():
    url = (
        f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )
    return create_engine(url)


# ── Run DDL ────────────────────────────────────────────────────────────────
def run_ddl(engine):
    with open(DDL_PATH, "r") as f:
        ddl = f.read()
    # Remove comment lines before splitting
    lines = [l for l in ddl.splitlines() if not l.strip().startswith("--")]
    ddl_clean = "\n".join(lines)
    with engine.connect() as conn:
        for statement in ddl_clean.split(";"):
            statement = statement.strip()
            if statement:
                conn.execute(text(statement))
                conn.commit()  # commit after every statement
    print("DDL executed successfully.")


# ── Step 1: Extract ────────────────────────────────────────────────────────
def extract() -> pd.DataFrame:
    """Load raw Excel data from WHO GHED database."""
    print("Extracting raw data...")
    df = pd.read_excel(INPUT_PATH, sheet_name="Data", engine="openpyxl")
    print(f"Raw records: {len(df)}")
    print(f"Columns: {df.columns.tolist()[:10]}...")
    
    return df


# ── Step 2: Transform ──────────────────────────────────────────────────────
def transform(df: pd.DataFrame):
    """
    Transformation steps:
    1. Extract unique countries from location/code/region/income columns
    2. Extract indicator metadata from column names
    3. Melt wide-format into long-format fact records
    4. Handle missing values and normalize types
    """
    print("\nTransforming data...")

    # ── Known meta columns ─────────────────────────────────────────────────
    META_COLS = ["location", "code", "region", "income", "year"]
    INDICATOR_COLS = [c for c in df.columns if c not in META_COLS]

    # ── Build countries table ──────────────────────────────────────────────
    countries = df[["location", "code", "region", "income"]].drop_duplicates(
        subset=["code"]
    ).copy()
    countries.columns = ["country_name", "country_code", "region", "income_group"]
    countries["country_code"]  = countries["country_code"].astype(str).str.strip().str.upper()
    countries["country_name"]  = countries["country_name"].astype(str).str.strip()
    countries["region"]        = countries["region"].fillna("Unknown")
    countries["income_group"]  = countries["income_group"].fillna("Unknown")
    countries = countries.dropna(subset=["country_code", "country_name"])
    countries["country_id"]    = range(1, len(countries) + 1)
    print(f"Countries: {len(countries)}")

    # ── Build indicators table ─────────────────────────────────────────────
    # Use a small human-readable label map for key indicators
    indicator_labels = {
        "che_gdp":     "Current Health Expenditure (% of GDP)",
        "che_pc_usd":  "Current Health Expenditure per Capita (USD)",
        "che":         "Current Health Expenditure (millions NCU)",
        "gghed":       "Government/Compulsory Health Expenditure (millions NCU)",
        "pvtd":        "Voluntary Health Expenditure (millions NCU)",
        "ext":         "External Health Expenditure (millions NCU)",
        "gghed_gdp":   "Government Health Expenditure (% of GDP)",
        "gghed_che":   "Government Health Expenditure (% of CHE)",
        "pvtd_che":    "Private Health Expenditure (% of CHE)",
        "oops_che":    "Out-of-Pocket Expenditure (% of CHE)",
    }

    indicators = pd.DataFrame({
        "indicator_code": INDICATOR_COLS,
        "indicator_name": [indicator_labels.get(c, c) for c in INDICATOR_COLS]
    })
    indicators["indicator_id"] = range(1, len(indicators) + 1)
    print(f"Indicators: {len(indicators)}")

    # ── Melt into long format ──────────────────────────────────────────────
    df_melted = df.melt(
        id_vars=META_COLS,
        value_vars=INDICATOR_COLS,
        var_name="indicator_code",
        value_name="value"
    )

    # ── Merge surrogate keys ───────────────────────────────────────────────
    df_melted["code"] = df_melted["code"].astype(str).str.strip().str.upper()

    facts = df_melted.merge(
        countries[["country_id", "country_code"]],
        left_on="code", right_on="country_code", how="left"
    )
    facts = facts.merge(
        indicators[["indicator_id", "indicator_code"]],
        on="indicator_code", how="left"
    )

    # ── Clean value and year ───────────────────────────────────────────────
    facts["value"] = pd.to_numeric(facts["value"], errors="coerce")
    facts["year"]  = pd.to_numeric(facts["year"],  errors="coerce")
    facts = facts.dropna(subset=["country_id", "indicator_id", "year"])
    facts["year"]         = facts["year"].astype(int)
    facts["country_id"]   = facts["country_id"].astype(int)
    facts["indicator_id"] = facts["indicator_id"].astype(int)

    # Keep only rows with actual values
    facts = facts[facts["value"].notna()]
    facts = facts[["country_id", "indicator_id", "year", "value"]].drop_duplicates(
        subset=["country_id", "indicator_id", "year"]
    )

    print(f"Fact records: {len(facts)}")
    return countries, indicators, facts

# ── Step 3: Load ───────────────────────────────────────────────────────────
def load(countries, indicators, facts, engine):
    """Load transformed data into MySQL."""
    print("\nLoading data...")

    # Load countries
    countries[["country_id", "country_code", "country_name",
                "region", "income_group"]].to_sql(
        "countries", engine, if_exists="append",
        index=False, method="multi", chunksize=500
    )
    print(f"countries loaded: {len(countries)} rows")

    # Load indicators
    indicators[["indicator_id", "indicator_code", "indicator_name"]].to_sql(
        "indicators", engine, if_exists="append",
        index=False, method="multi", chunksize=500
    )
    print(f"indicators loaded: {len(indicators)} rows")

    # Load facts
    facts.to_sql(
        "health_expenditure", engine, if_exists="append",
        index=False, method="multi", chunksize=1000
    )
    print(f"health_expenditure loaded: {len(facts)} rows")


# ── Main ───────────────────────────────────────────────────────────────────
def main():
    print("=" * 55)
    print(" WHO Global Health Expenditure — ETL Pipeline")
    print("=" * 55)

    engine = get_engine()
    run_ddl(engine)

    df = extract()
    countries, indicators, facts = transform(df)
    load(countries, indicators, facts, engine)

    print("\n ETL pipeline complete.")


if __name__ == "__main__":
    main()