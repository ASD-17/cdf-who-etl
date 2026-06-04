-- ============================================================
-- WHO Global Health Expenditure ETL — Database Schema
-- Database: MySQL
-- Tables: countries (raw), indicators (raw), health_expenditure (transformed)
-- ============================================================

DROP TABLE IF EXISTS health_expenditure;
DROP TABLE IF EXISTS indicators;
DROP TABLE IF EXISTS countries;

-- ── Raw Table 1: Countries ───────────────────────────────────
CREATE TABLE countries (
    country_id      INT AUTO_INCREMENT PRIMARY KEY,
    country_code    VARCHAR(10)  NOT NULL,
    country_name    VARCHAR(150) NOT NULL,
    region          VARCHAR(100),
    income_group    VARCHAR(100),
    CONSTRAINT uq_country_code UNIQUE (country_code)
);

-- ── Raw Table 2: Indicators ──────────────────────────────────
CREATE TABLE indicators (
    indicator_id    INT AUTO_INCREMENT PRIMARY KEY,
    indicator_code  VARCHAR(50)  NOT NULL,
    indicator_name  VARCHAR(255) NOT NULL,
    CONSTRAINT uq_indicator_code UNIQUE (indicator_code)
);

-- ── Transformed Table: Health Expenditure ────────────────────
CREATE TABLE health_expenditure (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    country_id      INT          NOT NULL,
    indicator_id    INT          NOT NULL,
    year            SMALLINT     NOT NULL,
    value           DECIMAL(20, 4),
    FOREIGN KEY (country_id)   REFERENCES countries(country_id),
    FOREIGN KEY (indicator_id) REFERENCES indicators(indicator_id),
    CONSTRAINT uq_fact UNIQUE (country_id, indicator_id, year)
);

-- ── Indexes ──────────────────────────────────────────────────
CREATE INDEX idx_he_country   ON health_expenditure(country_id);
CREATE INDEX idx_he_indicator ON health_expenditure(indicator_id);
CREATE INDEX idx_he_year      ON health_expenditure(year);