# SiteSpect TTFB Test Toolkit

## Purpose
This project measures and compares Time To First Byte (TTFB) for `https://tst.philips.com.sg/` under two cookie-based scenarios:

1. `with Sitespect`
2. `without Sitespect`

It includes:

1. A runner script that performs repeated HTTP tests, captures TTFB, and stores per-run artifacts.
2. An aggregation script that converts TTFB logs into an Excel report with summary statistics and delta metrics.

## Requirements

1. Python 3.9+ (tested with Python 3.14).
2. Internet access to reach `https://tst.philips.com.sg/`.
3. Python packages in `requirements.txt`: `requests`, `openpyxl`.

## Installation

From the project root:

```bash
python -m pip install -r requirements.txt
```

## Script 1: Run TTFB Tests

File: `mass_ttfb_test.py`

### What it does

1. Runs both scenarios for each test run.
2. Measures TTFB (ms) for the HTML response.
3. Writes scenario logs: `results/with_sitespect/ttfb_runs.log`, `results/without_sitespect/ttfb_runs.log`.
4. Writes per-run artifacts: HTML in `results/<scenario>/html/*.html` and response headers in `results/<scenario>/headers/*.txt`.
5. Adds anti-bot behavior: random scenario order, random delay with jitter, and realistic browser headers/user agents.

### Required argument

```bash
python mass_ttfb_test.py --runs 50
```

### Optional arguments

1. `--url` (default: `https://tst.philips.com.sg/`)
2. `--output-dir` (default: `results`)
3. `--min-delay` (default: `1.5`)
4. `--max-delay` (default: `4.5`)
5. `--jitter` (default: `0.6`)
6. `--timeout` (default: `30.0`)

Example:

```bash
python mass_ttfb_test.py --runs 20 --min-delay 2 --max-delay 6 --jitter 1.0
```

## Script 2: Aggregate Logs to Excel

File: `aggregate_ttfb_to_excel.py`

### What it does

Reads both scenario `ttfb_runs.log` files and creates an Excel workbook with:

1. Column 1: scenario 1 timestamp
2. Column 2: scenario 1 TTFB (ms)
3. Column 3: scenario 2 timestamp
4. Column 4: scenario 2 TTFB (ms)
5. Average and median rows for columns 2 and 4
6. Delta summary section where delta is `Scenario 1 TTFB - Scenario 2 TTFB`, including `Average Delta` and `Median Delta`.

### Default run

```bash
python aggregate_ttfb_to_excel.py
```

Default inputs:

1. `results/with_sitespect/ttfb_runs.log`
2. `results/without_sitespect/ttfb_runs.log`

Default output:

1. `results/ttfb_aggregate.xlsx`

### Optional arguments

1. `--scenario1-log`
2. `--scenario2-log`
3. `--output`
4. `--scenario1-name`
5. `--scenario2-name`

Example:

```bash
python aggregate_ttfb_to_excel.py --output results/my_report.xlsx
```

## How To View Results

### Raw run output

1. Open `results/with_sitespect/ttfb_runs.log`
2. Open `results/without_sitespect/ttfb_runs.log`

Each line contains:

1. UTC timestamp
2. run number
3. TTFB in milliseconds

### Per-run artifacts

1. HTML snapshots:
   `results/with_sitespect/html/`, `results/without_sitespect/html/`
2. Response headers:
   `results/with_sitespect/headers/`, `results/without_sitespect/headers/`

### Aggregated Excel report

1. Generate with:
   `python aggregate_ttfb_to_excel.py`
2. Open:
   `results/ttfb_aggregate.xlsx`
3. Review:
   per-run side-by-side comparison, average/median for each scenario, and average/median delta section.
