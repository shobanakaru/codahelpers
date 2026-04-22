from __future__ import annotations

import argparse
from pathlib import Path

from app.service import check_studies, read_input_csv, results_to_excel_bytes


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check image availability for studies from a CSV and write an Excel file."
    )
    parser.add_argument("--input", required=True, help="Path to the input CSV file.")
    parser.add_argument("--output", required=True, help="Path to the output Excel file.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    input_rows = read_input_csv(input_path.read_bytes())
    results = check_studies(input_rows)
    output_path.write_bytes(results_to_excel_bytes(results))


if __name__ == "__main__":
    main()
