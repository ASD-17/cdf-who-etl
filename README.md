# WHO Global Health Expenditure — ETL Pipeline

> End-to-end Python ETL pipeline ingesting WHO Global Health Expenditure
> data into a normalized MySQL relational database.

## Dataset

- **Source:** WHO Global Health Expenditure Database (GHED)
- **Download:** https://apps.who.int/nha/database
- **File:** `GHED_data.xlsx`
- **Coverage:** 190+ countries, multiple health expenditure indicators, 2000–2021

## Database Schema

```
countries (country_id, country_code, country_name, region, income_group)
    ↕
health_expenditure (id, country_id, indicator_id, year, value)
    ↕
indicators (indicator_id, indicator_code, indicator_name)
```

## Setup Instructions

### 1. Clone the repo
```bash
git clone https://github.com/ASD-17/cdf-who-etl.git
cd cdf-who-etl
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up MySQL database
```sql
CREATE DATABASE cdf_who_etl;
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env with your MySQL credentials
```

### 5. Download dataset
- Go to: https://apps.who.int/nha/database
- Download GHED_data.xlsx
- Place it in the `data/` folder

### 6. Run the ETL pipeline
```bash
python3 python/etl.py
```

### 7. Verify data
Run `sql/verify.sql` in MySQL Workbench.

## Project Structure

```
cdf-who-etl/
├── data/               ← dataset (not tracked in git)
├── python/
│   └── etl.py          ← ETL pipeline
├── sql/
│   ├── ddl.sql         ← database schema
│   └── verify.sql      ← verification queries
├── .env.example
├── requirements.txt
└── README.md
```

## Tech Stack

| Layer         | Technology              |
|---------------|-------------------------|
| Language      | Python 3.12             |
| Data Source   | WHO GHED (Excel)        |
| Processing    | Pandas                  |
| Database      | MySQL                   |
| ORM/Connector | SQLAlchemy + PyMySQL    |