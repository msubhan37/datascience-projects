# ETL with Python — World's Largest Banks

**Project 01 | Cloud Data Engineering Roadmap**

This project extracts the market-capitalization data for the world's largest banks, converts the values from USD into GBP, EUR and INR, and loads the result into a CSV file and an SQLite database.

## ETL architecture

1. **Extract:** Download the bank table from the archived Wikipedia page.
2. **Transform:** Read exchange rates from `input/exchange_rate.csv` and calculate three converted market-cap columns.
3. **Load:** Save the transformed dataset to `output/Largest_banks_data.csv` and `output/Banks.db`.
4. **Verify:** Run SQL queries against the SQLite database.
5. **Log:** Record each stage in `logs/code_log.txt`.

## Project structure

```text
etl-with-python-sqlite/
├── input/
│   └── exchange_rate.csv
├── logs/
│   └── code_log.txt
├── notebooks/
│   └── etl_walkthrough.ipynb
├── output/
│   └── (generated CSV and SQLite database)
├── banks_project.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Requirements

- Python 3.10 or newer
- Internet connection (needed to extract the source table)
- VS Code or another Python editor

SQLite is included with Python; a separate SQLite installation is not required for this script.

## Setup on Windows

Open the project folder in VS Code, then run these commands in the terminal:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run the ETL pipeline

```powershell
python banks_project.py
```

The script will create the `output` and `logs` folders/files if they do not exist. It will generate:

- `output/Largest_banks_data.csv`
- `output/Banks.db` — SQLite database containing the `Largest_banks` table
- `logs/code_log.txt`

## Verify the database

```powershell
python banks_project.py --check-db
```

You can also open `output/Banks.db` with a SQLite database viewer and run:

```sql
SELECT * FROM Largest_banks LIMIT 5;
SELECT COUNT(*) FROM Largest_banks;
SELECT ROUND(AVG(MC_GBP_Billion), 2) FROM Largest_banks;
SELECT "Bank name" FROM Largest_banks LIMIT 5;
```

## Exchange rates

The values in `input/exchange_rate.csv` are the project-provided example rates. They are not live exchange rates. Edit this CSV if your assignment specifies different values.

## Notes

- The ETL script requires internet access because the source data is downloaded at runtime.
- The source website or archived page may change. If extraction fails because the page structure has changed, inspect the source page and update the extraction selector.
- Running the pipeline again replaces the existing CSV and SQLite table with the latest extracted result.
