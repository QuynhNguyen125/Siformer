import argparse
import ast
import csv
from pathlib import Path

import pandas as pd


DEFAULT_DIR = Path(r"Q:\TTI\Siformer\wlasl-data")


def list_csv_files(data_dir: Path) -> list[Path]:
    return sorted(path for path in data_dir.glob("*.csv") if path.is_file())


def parse_cell(value: str):
    if value is None:
        return None

    text = value.strip()
    if not text:
        return text

    if text.startswith("[") and text.endswith("]"):
        try:
            return ast.literal_eval(text)
        except (ValueError, SyntaxError):
            return text

    try:
        return ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return text


def summarize_value(column: str, raw_value: str) -> str:
    parsed = parse_cell(raw_value)

    if isinstance(parsed, list):
        preview = parsed[:5]
        return (
            f"{column}: list, len={len(parsed)}, "
            f"first_items={preview}"
        )

    return f"{column}: {type(parsed).__name__}, value={parsed}"


def inspect_csv(file_path: Path, preview_columns: int, preview_rows: int) -> None:
    with file_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []

        print(f"File: {file_path}")
        print(f"Total columns: {len(fieldnames)}")
        print()

        print("First columns:")
        for name in fieldnames[:preview_columns]:
            print(f"  - {name}")

        if len(fieldnames) > preview_columns:
            print(f"  ... and {len(fieldnames) - preview_columns} more columns")

        print()

        rows = []
        for row_index, row in enumerate(reader):
            rows.append(row)
            if row_index + 1 >= preview_rows:
                break

    print(f"Preview rows loaded: {len(rows)}")
    print()

    if not rows:
        print("The file has no data rows.")
        return

    first_row = rows[0]

    special_columns = [name for name in fieldnames if name in {"labels", "video_fps", "video_size_width", "video_size_height"}]
    sequence_columns = [name for name in fieldnames if name.endswith("_X") or name.endswith("_Y")]

    print("Special columns found:")
    if special_columns:
        for name in special_columns:
            print(f"  - {name}")
    else:
        print("  - none")

    print()
    print("Sample structure from the first row:")

    shown = set()
    for name in special_columns[:4]:
        print(f"  - {summarize_value(name, first_row.get(name, ''))}")
        shown.add(name)

    for name in sequence_columns[:6]:
        if name in shown:
            continue
        print(f"  - {summarize_value(name, first_row.get(name, ''))}")
        shown.add(name)

    print()
    print("Row count estimate:")
    print("  - This script only previews a few rows to stay lightweight.")
    print("  - If you need the exact number of rows, run with --count-rows.")


def preview_as_dataframe(file_path: Path, preview_rows: int, preview_columns: int, transpose: bool) -> None:
    df = pd.read_csv(file_path, nrows=preview_rows)

    print(f"File: {file_path}")
    print(f"DataFrame shape (preview): {df.shape}")
    print()

    if len(df.columns) > preview_columns:
        shown_columns = list(df.columns[:preview_columns])
        df = df[shown_columns]
        print(f"Showing first {preview_columns} columns only")
        print()

    with pd.option_context(
        "display.max_columns", None,
        "display.max_colwidth", 80,
        "display.width", 200,
    ):
        if transpose:
            print(df.T)
        else:
            print(df)


def count_rows(file_path: Path) -> int:
    with file_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        next(reader, None)
        return sum(1 for _ in reader)


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect the structure of a WLASL CSV file.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DIR,
        help="Directory containing WLASL CSV files.",
    )
    parser.add_argument(
        "--file",
        type=str,
        default="",
        help="CSV filename to inspect. Example: WLASL100_train_25fps.csv",
    )
    parser.add_argument(
        "--preview-columns",
        type=int,
        default=20,
        help="How many column names to print.",
    )
    parser.add_argument(
        "--preview-rows",
        type=int,
        default=1,
        help="How many rows to read for preview.",
    )
    parser.add_argument(
        "--count-rows",
        action="store_true",
        help="Count the exact number of data rows.",
    )
    parser.add_argument(
        "--as-dataframe",
        action="store_true",
        help="Preview the file directly as a pandas DataFrame.",
    )
    parser.add_argument(
        "--transpose",
        action="store_true",
        help="When using --as-dataframe, transpose the preview for easier reading.",
    )
    args = parser.parse_args()

    csv_files = list_csv_files(args.data_dir)
    if not csv_files:
        raise SystemExit(f"No CSV files found in: {args.data_dir}")

    if not args.file:
        print("Available CSV files:")
        for path in csv_files:
            print(f"  - {path.name}")
        print()
        print("Use --file <filename> to inspect one of them.")
        return

    file_path = args.data_dir / args.file
    if not file_path.exists():
        raise SystemExit(f"File not found: {file_path}")

    if args.as_dataframe:
        preview_as_dataframe(
            file_path=file_path,
            preview_rows=args.preview_rows,
            preview_columns=args.preview_columns,
            transpose=args.transpose,
        )
    else:
        inspect_csv(
            file_path=file_path,
            preview_columns=args.preview_columns,
            preview_rows=args.preview_rows,
        )

    if args.count_rows:
        total_rows = count_rows(file_path)
        print()
        print(f"Exact data rows: {total_rows}")


if __name__ == "__main__":
    main()
