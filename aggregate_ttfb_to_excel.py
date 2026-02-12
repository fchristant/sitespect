#!/usr/bin/env python3
"""Aggregate TTFB logs into a single Excel file."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median
from typing import Dict, List, Optional

from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet


LOG_LINE_PATTERN = re.compile(
    r"^(?P<timestamp>\S+)\s+\|\s+run=(?P<run>\d+)\s+\|\s+ttfb_ms=(?P<ttfb>[^|]+?)(?:\s+\|.*)?$"
)


@dataclass
class RunEntry:
    timestamp: str
    ttfb_value: Optional[float]
    ttfb_raw: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create an Excel aggregation of TTFB values from two scenario logs."
    )
    parser.add_argument(
        "--scenario1-log",
        default="results/with_sitespect/ttfb_runs.log",
        help="Path to Scenario 1 log file (default: with_sitespect log).",
    )
    parser.add_argument(
        "--scenario2-log",
        default="results/without_sitespect/ttfb_runs.log",
        help="Path to Scenario 2 log file (default: without_sitespect log).",
    )
    parser.add_argument(
        "--output",
        default="results/ttfb_aggregate.xlsx",
        help="Output Excel path.",
    )
    parser.add_argument(
        "--scenario1-name",
        default="Scenario 1 (with Sitespect)",
        help="Label used in Excel header for scenario 1.",
    )
    parser.add_argument(
        "--scenario2-name",
        default="Scenario 2 (without Sitespect)",
        help="Label used in Excel header for scenario 2.",
    )
    return parser.parse_args()


def parse_log(path: Path) -> Dict[int, RunEntry]:
    if not path.exists():
        raise FileNotFoundError(f"Log file not found: {path}")

    results: Dict[int, RunEntry] = {}
    with path.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line:
                continue

            match = LOG_LINE_PATTERN.match(line)
            if not match:
                continue

            run_number = int(match.group("run"))
            timestamp = match.group("timestamp")
            ttfb_raw = match.group("ttfb").strip()
            try:
                ttfb_value: Optional[float] = float(ttfb_raw)
            except ValueError:
                ttfb_value = None

            results[run_number] = RunEntry(
                timestamp=timestamp,
                ttfb_value=ttfb_value,
                ttfb_raw=ttfb_raw,
            )

    return results


def format_sheet(
    ws: Worksheet,
    scenario1_name: str,
    scenario2_name: str,
    scenario1_data: Dict[int, RunEntry],
    scenario2_data: Dict[int, RunEntry],
) -> None:
    ws.title = "TTFB Aggregate"
    ws.append(
        [
            f"{scenario1_name} Timestamp",
            f"{scenario1_name} TTFB (ms)",
            f"{scenario2_name} Timestamp",
            f"{scenario2_name} TTFB (ms)",
        ]
    )

    all_runs = sorted(set(scenario1_data.keys()) | set(scenario2_data.keys()))

    scenario1_numeric: List[float] = []
    scenario2_numeric: List[float] = []
    delta_numeric: List[float] = []

    for run_number in all_runs:
        s1 = scenario1_data.get(run_number)
        s2 = scenario2_data.get(run_number)

        s1_timestamp = s1.timestamp if s1 else ""
        s2_timestamp = s2.timestamp if s2 else ""

        if s1 and s1.ttfb_value is not None:
            s1_ttfb: object = s1.ttfb_value
            scenario1_numeric.append(s1.ttfb_value)
        elif s1:
            s1_ttfb = s1.ttfb_raw
        else:
            s1_ttfb = ""

        if s2 and s2.ttfb_value is not None:
            s2_ttfb: object = s2.ttfb_value
            scenario2_numeric.append(s2.ttfb_value)
        elif s2:
            s2_ttfb = s2.ttfb_raw
        else:
            s2_ttfb = ""

        if s1 and s1.ttfb_value is not None and s2 and s2.ttfb_value is not None:
            delta_numeric.append(s1.ttfb_value - s2.ttfb_value)

        ws.append([s1_timestamp, s1_ttfb, s2_timestamp, s2_ttfb])

    data_end_row = ws.max_row
    average_row = data_end_row + 1
    median_row = data_end_row + 2

    ws.cell(row=average_row, column=1, value="Average")
    ws.cell(
        row=average_row,
        column=2,
        value=mean(scenario1_numeric) if scenario1_numeric else "N/A",
    )
    ws.cell(row=average_row, column=3, value="Average")
    ws.cell(
        row=average_row,
        column=4,
        value=mean(scenario2_numeric) if scenario2_numeric else "N/A",
    )

    ws.cell(row=median_row, column=1, value="Median")
    ws.cell(
        row=median_row,
        column=2,
        value=median(scenario1_numeric) if scenario1_numeric else "N/A",
    )
    ws.cell(row=median_row, column=3, value="Median")
    ws.cell(
        row=median_row,
        column=4,
        value=median(scenario2_numeric) if scenario2_numeric else "N/A",
    )

    delta_section_row = median_row + 2
    delta_average_row = delta_section_row + 1
    delta_median_row = delta_section_row + 2

    ws.cell(row=delta_section_row, column=1, value="Delta Summary (Scenario 1 - Scenario 2)")
    ws.cell(row=delta_average_row, column=1, value="Average Delta")
    ws.cell(
        row=delta_average_row,
        column=2,
        value=mean(delta_numeric) if delta_numeric else "N/A",
    )
    ws.cell(row=delta_median_row, column=1, value="Median Delta")
    ws.cell(
        row=delta_median_row,
        column=2,
        value=median(delta_numeric) if delta_numeric else "N/A",
    )

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=2, max_col=2):
        for cell in row:
            if isinstance(cell.value, (int, float)):
                cell.number_format = "0.00"

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=4, max_col=4):
        for cell in row:
            if isinstance(cell.value, (int, float)):
                cell.number_format = "0.00"

    ws.freeze_panes = "A2"
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 34
    ws.column_dimensions["D"].width = 30


def main() -> None:
    args = parse_args()

    scenario1_log = Path(args.scenario1_log)
    scenario2_log = Path(args.scenario2_log)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    scenario1_data = parse_log(scenario1_log)
    scenario2_data = parse_log(scenario2_log)

    wb = Workbook()
    ws = wb.active
    format_sheet(
        ws=ws,
        scenario1_name=args.scenario1_name,
        scenario2_name=args.scenario2_name,
        scenario1_data=scenario1_data,
        scenario2_data=scenario2_data,
    )
    wb.save(output_path)

    print(f"Excel report written: {output_path}")


if __name__ == "__main__":
    main()
