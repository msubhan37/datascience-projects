"""
ETL Project 01: Acquiring and processing information on the world's largest banks.

Pipeline:
1. Extract bank market-cap data from Wikipedia (Internet required).
2. Transform USD market capitalization into GBP, EUR and INR.
3. Load the transformed data into CSV and SQLite.
4. Run verification queries and write progress logs.
"""
from __future__ import annotations

import argparse
import logging
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from bs4 import BeautifulSoup
from io import StringIO

BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

SOURCE_URL = (
    "https://web.archive.org/web/20230908091635/"
    "https://en.wikipedia.org/wiki/List_of_largest_banks"
)
EXCHANGE_RATE_FILE = INPUT_DIR / "exchange_rate.csv"
OUTPUT_CSV = OUTPUT_DIR / "Largest_banks_data.csv"
DATABASE_FILE = OUTPUT_DIR / "Banks.db"
TABLE_NAME = "Largest_banks"


def setup_logging() -> None:
    """Create folders and configure logging to file and console."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_DIR / "code_log.txt", encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )


def log_progress(message: str) -> None:
    """Record the current ETL stage."""
    logging.info(message)


def extract(url: str = SOURCE_URL) -> pd.DataFrame:
    """Download the source page and extract the bank market-cap table."""
    log_progress("Starting data extraction.")
    headers = {"User-Agent": "Mozilla/5.0 (compatible; Python ETL learning project)"}

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(
            "Could not download the bank data. Check your internet connection "
            "and try again."
        ) from exc

    soup = BeautifulSoup(response.text, "html.parser")
    heading = soup.find(string=lambda value: value and "By market capitalization" in value)
    if heading is None:
        raise ValueError("Could not find the 'By market capitalization' section.")

    table = heading.find_parent().find_next("table")
    if table is None:
        raise ValueError("Could not find the bank data table on the source page.")

    dataframes = pd.read_html(StringIO(str(table)))
    if not dataframes:
        raise ValueError("The source table was found but contained no readable data.")

    df = dataframes[0]
    # Wikipedia tables can occasionally contain multi-level column headers.
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [
            " ".join(str(part) for part in col if str(part) != "nan").strip()
            for col in df.columns
        ]

    log_progress(f"Extraction complete: {len(df)} rows retrieved.")
    return df


def transform(df: pd.DataFrame, exchange_rate_path: Path = EXCHANGE_RATE_FILE) -> pd.DataFrame:
    """Add market-cap values in GBP, EUR and INR to a copy of the source data."""
    log_progress("Starting data transformation.")
    result = df.copy()

    # Normalize common column-name variations.
    market_cap_col = next(
        (col for col in result.columns
         if "market cap" in str(col).lower() and "us" in str(col).lower()),
        None,
    )
    if market_cap_col is None:
        raise KeyError(
            "Market-cap column was not found. Available columns: "
            + ", ".join(map(str, result.columns))
        )

    rates_df = pd.read_csv(exchange_rate_path)
    required_columns = {"Currency", "Rate"}
    if not required_columns.issubset(rates_df.columns):
        raise ValueError("exchange_rate.csv must contain Currency and Rate columns.")

    rates = rates_df.set_index("Currency")["Rate"].astype(float).to_dict()
    for currency in ("GBP", "EUR", "INR"):
        if currency not in rates:
            raise ValueError(f"Exchange rate for {currency} is missing.")

    result[market_cap_col] = pd.to_numeric(
        result[market_cap_col].astype(str).str.replace(",", "", regex=False),
        errors="coerce",
    )
    if result[market_cap_col].isna().any():
        raise ValueError("Some market-cap values could not be converted to numbers.")

    result["MC_GBP_Billion"] = (result[market_cap_col] * rates["GBP"]).round(2)
    result["MC_EUR_Billion"] = (result[market_cap_col] * rates["EUR"]).round(2)
    result["MC_INR_Billion"] = (result[market_cap_col] * rates["INR"]).round(2)

    log_progress("Transformation complete.")
    return result


def load_to_csv(df: pd.DataFrame, output_path: Path = OUTPUT_CSV) -> None:
    """Save transformed data to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")
    log_progress(f"CSV file saved: {output_path.relative_to(BASE_DIR)}")


def load_to_db(
    df: pd.DataFrame,
    database_path: Path = DATABASE_FILE,
    table_name: str = TABLE_NAME,
) -> None:
    """Load transformed data into an SQLite table."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        df.to_sql(table_name, connection, if_exists="replace", index=False)
    log_progress(f"Data loaded into SQLite database table: {table_name}")


def run_query(query: str, database_path: Path = DATABASE_FILE) -> list[tuple[Any, ...]]:
    """Execute a read-only SQL query and return all rows."""
    with sqlite3.connect(database_path) as connection:
        cursor = connection.cursor()
        cursor.execute(query)
        return cursor.fetchall()


def run_etl() -> None:
    """Run the complete ETL pipeline."""
    setup_logging()
    log_progress("Preliminaries complete. Initiating ETL process.")

    raw_df = extract()
    transformed_df = transform(raw_df)

    load_to_csv(transformed_df)
    load_to_db(transformed_df)

    log_progress("Running database verification queries.")
    queries = {
        "All bank records (first 5)": f'SELECT * FROM "{TABLE_NAME}" LIMIT 5;',
        "Average market cap in GBP": (
            f'SELECT ROUND(AVG(MC_GBP_Billion), 2) FROM "{TABLE_NAME}";'
        ),
        "First 5 bank names": f'SELECT "Bank name" FROM "{TABLE_NAME}" LIMIT 5;',
        "Total records": f'SELECT COUNT(*) FROM "{TABLE_NAME}";',
    }

    for title, query in queries.items():
        print(f"\n{title}:")
        for row in run_query(query):
            print(row)

    log_progress("ETL process completed successfully.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Largest Banks ETL pipeline.")
    parser.add_argument(
        "--check-db",
        action="store_true",
        help="Run a simple verification query on the existing SQLite database.",
    )
    args = parser.parse_args()

    setup_logging()
    if args.check_db:
        print("Rows in database:", run_query(f'SELECT COUNT(*) FROM "{TABLE_NAME}";'))
    else:
        run_etl()
