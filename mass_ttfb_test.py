#!/usr/bin/env python3
"""Mass TTFB testing script for https://tst.philips.com.sg/."""

from __future__ import annotations

import argparse
import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

import requests
from requests import Response
from requests.exceptions import RequestException


TARGET_URL = "https://tst.philips.com.sg/"


USER_AGENTS = [
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/18.1 Safari/605.1.15"
    ),
    (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    ),
]


ACCEPT_LANGUAGES = [
    "en-US,en;q=0.9",
    "en-SG,en;q=0.9,zh-CN;q=0.8",
    "en-GB,en;q=0.9",
]


@dataclass(frozen=True)
class Scenario:
    slug: str
    name: str
    cookies: Dict[str, str]


SCENARIOS = [
    Scenario(
        slug="with_sitespect",
        name="with Sitespect",
        cookies={
            "notice_preferences": "1:",
            "notice_gdpr_prefs": "0,1,2,3:",
            "www_usa.philips.com_notice_newpoptime": "1708529400000",
        },
    ),
    Scenario(
        slug="without_sitespect",
        name="without Sitespect",
        cookies={
            "notice_preferences": "1:",
            "notice_gdpr_prefs": "0,1:",
            "www_usa.philips.com_notice_newpoptime": "1708529400000",
        },
    ),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run mass TTFB tests for Philips page with two cookie scenarios."
    )
    parser.add_argument(
        "--runs",
        type=int,
        required=True,
        help="Number of runs to execute per scenario.",
    )
    parser.add_argument(
        "--url",
        default=TARGET_URL,
        help=f"Target URL to test (default: {TARGET_URL}).",
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory where logs and artifacts will be written.",
    )
    parser.add_argument(
        "--min-delay",
        type=float,
        default=1.5,
        help="Minimum delay between requests in seconds.",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=4.5,
        help="Maximum delay between requests in seconds.",
    )
    parser.add_argument(
        "--jitter",
        type=float,
        default=0.6,
        help="Additional random +/- jitter (seconds) added to each delay.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="HTTP timeout in seconds.",
    )
    return parser.parse_args()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def timestamp_z(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def timestamp_filename(dt: datetime) -> str:
    return dt.strftime("%Y%m%dT%H%M%SZ")


def validate_args(args: argparse.Namespace) -> None:
    if args.runs < 1:
        raise ValueError("--runs must be >= 1")
    if args.min_delay < 0 or args.max_delay < 0:
        raise ValueError("--min-delay and --max-delay must be >= 0")
    if args.min_delay > args.max_delay:
        raise ValueError("--min-delay cannot be greater than --max-delay")
    if args.jitter < 0:
        raise ValueError("--jitter must be >= 0")
    if args.timeout <= 0:
        raise ValueError("--timeout must be > 0")


def build_headers() -> Dict[str, str]:
    user_agent = random.choice(USER_AGENTS)
    accept_language = random.choice(ACCEPT_LANGUAGES)
    return {
        "User-Agent": user_agent,
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
            "image/webp,image/apng,*/*;q=0.8"
        ),
        "Accept-Language": accept_language,
        # Keep encodings to ones requests handles without optional extras.
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    }


def fetch_html_with_ttfb(
    url: str,
    scenario: Scenario,
    timeout_seconds: float,
) -> Tuple[Response, str, float]:
    headers = build_headers()
    start = time.perf_counter()

    response = requests.get(
        url=url,
        headers=headers,
        cookies=scenario.cookies,
        stream=True,
        timeout=timeout_seconds,
        allow_redirects=True,
    )

    response.raw.decode_content = True
    first_byte = response.raw.read(1)
    first_byte_at = time.perf_counter()
    body = first_byte + response.raw.read()
    ttfb_ms = (first_byte_at - start) * 1000.0

    encoding = response.encoding or response.apparent_encoding or "utf-8"
    html_text = body.decode(encoding, errors="replace")
    return response, html_text, ttfb_ms


def write_header_artifact(
    path: Path,
    scenario: Scenario,
    run_number: int,
    run_ts: str,
    response: Response | None,
    ttfb_ms: float | None,
    error: str | None,
) -> None:
    lines = [
        f"timestamp_utc: {run_ts}",
        f"scenario: {scenario.name}",
        f"run: {run_number}",
    ]

    if ttfb_ms is None:
        lines.append("ttfb_ms: ERROR")
    else:
        lines.append(f"ttfb_ms: {ttfb_ms:.2f}")

    if response is not None:
        lines.extend(
            [
                f"final_url: {response.url}",
                f"status_code: {response.status_code}",
                f"reason: {response.reason}",
                "response_headers:",
            ]
        )
        for key, value in response.headers.items():
            lines.append(f"{key}: {value}")
    else:
        lines.append("response_headers: unavailable")

    if error:
        lines.append(f"error: {error}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def ensure_dirs(base_dir: Path, scenario: Scenario) -> tuple[Path, Path, Path]:
    scenario_dir = base_dir / scenario.slug
    html_dir = scenario_dir / "html"
    header_dir = scenario_dir / "headers"
    html_dir.mkdir(parents=True, exist_ok=True)
    header_dir.mkdir(parents=True, exist_ok=True)
    log_file = scenario_dir / "ttfb_runs.log"
    return html_dir, header_dir, log_file


def sleep_with_jitter(min_delay: float, max_delay: float, jitter: float) -> None:
    base_delay = random.uniform(min_delay, max_delay)
    jitter_offset = random.uniform(-jitter, jitter)
    final_delay = max(0.0, base_delay + jitter_offset)
    time.sleep(final_delay)


def run_tests(args: argparse.Namespace) -> None:
    output_root = Path(args.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)

    total_steps = args.runs * len(SCENARIOS)
    current_step = 0

    for run_number in range(1, args.runs + 1):
        scenarios_this_round = SCENARIOS[:]
        random.shuffle(scenarios_this_round)

        for scenario in scenarios_this_round:
            current_step += 1

            html_dir, header_dir, log_file = ensure_dirs(output_root, scenario)
            run_dt = now_utc()
            run_ts = timestamp_z(run_dt)
            file_ts = timestamp_filename(run_dt)

            html_file = html_dir / f"run_{run_number:04d}_{file_ts}.html"
            header_file = header_dir / f"run_{run_number:04d}_{file_ts}.txt"

            response: Response | None = None
            ttfb_ms: float | None = None
            error: str | None = None

            try:
                response, html_text, ttfb_ms = fetch_html_with_ttfb(
                    url=args.url,
                    scenario=scenario,
                    timeout_seconds=args.timeout,
                )
                html_file.write_text(html_text, encoding="utf-8")
                log_line = f"{run_ts} | run={run_number} | ttfb_ms={ttfb_ms:.2f}"
                print(f"{scenario.name} | {log_line}")
            except RequestException as exc:
                error = str(exc)
                html_file.write_text("", encoding="utf-8")
                log_line = f"{run_ts} | run={run_number} | ttfb_ms=ERROR | error={error}"
                print(f"{scenario.name} | {log_line}")
            finally:
                write_header_artifact(
                    path=header_file,
                    scenario=scenario,
                    run_number=run_number,
                    run_ts=run_ts,
                    response=response,
                    ttfb_ms=ttfb_ms,
                    error=error,
                )
                with log_file.open("a", encoding="utf-8") as fh:
                    fh.write(log_line + "\n")
                if response is not None:
                    response.close()

            if current_step < total_steps:
                sleep_with_jitter(args.min_delay, args.max_delay, args.jitter)


def main() -> None:
    args = parse_args()
    validate_args(args)
    run_tests(args)


if __name__ == "__main__":
    main()
