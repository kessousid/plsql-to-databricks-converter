#!/usr/bin/env python3
"""CLI entry point for batch Oracle PL/SQL to Databricks conversion.

Usage:
  python cli.py <input_path> <output_dir> [--format pyspark|databricks_sql] [--catalog main] [--schema default]

Examples:
  python cli.py ./oracle_files ./output
  python cli.py ./oracle_files ./output --format databricks_sql
  python cli.py single_file.sql ./output --format pyspark
"""

import argparse
import os
import sys
import uuid

# Ensure the project root is on sys.path so `src.*` imports work
_project_root = os.path.dirname(os.path.abspath(__file__))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from src.parser.compilation_unit_splitter import split_units
from src.parser.parser import parse_plsql
from src.converter.orchestrator import ConversionOrchestrator
from src.generator.pyspark_generator import generate_pyspark_file
from src.generator.databricks_sql_generator import generate_databricks_sql_file
from src.reporting.report_model import ConversionReport, FileReport
from src.reporting.html_report import generate_html_report
from src.utils.config import OutputFormat
from src.utils.file_utils import discover_files, read_text, write_text

EXTENSIONS = (".sql", ".prc", ".fnc", ".pks", ".pkb", ".trg")


def convert_file(source: str, filename: str, output_format: OutputFormat):
    """Run the full conversion pipeline on a single source string.

    Returns a list of dicts with per-unit results.
    """
    units = split_units(source)
    if not units:
        return [{
            "name": filename,
            "code": "",
            "confidence": 0.0,
            "warnings": ["No compilation units found"],
            "errors": ["Could not parse any PL/SQL units from this file"],
            "source_type": "",
        }]

    results = []
    orch = ConversionOrchestrator(output_format)
    for unit in units:
        try:
            ast_node = parse_plsql(unit.source)
        except Exception as exc:
            results.append({
                "name": unit.name,
                "code": "",
                "confidence": 0.0,
                "warnings": [],
                "errors": [f"Parse error: {exc}"],
                "source_type": str(unit.unit_type.value) if unit.unit_type else "",
            })
            continue

        conv_result = orch.convert(ast_node, name=unit.name)

        if output_format == OutputFormat.PYSPARK:
            generated = generate_pyspark_file(conv_result)
            ext = ".py"
        else:
            generated = generate_databricks_sql_file(conv_result)
            ext = ".sql"

        results.append({
            "name": unit.name,
            "output_filename": f"{unit.name}{ext}",
            "code": generated,
            "confidence": conv_result.confidence,
            "warnings": conv_result.warnings,
            "errors": conv_result.errors,
            "source_type": conv_result.source_type,
        })

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Oracle PL/SQL to Databricks batch converter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python cli.py ./oracle_files ./output
  python cli.py ./oracle_files ./output --format databricks_sql
  python cli.py single_file.sql ./output --format pyspark --catalog analytics --schema bronze
""",
    )
    parser.add_argument("input_path", help="Input file or directory containing PL/SQL files")
    parser.add_argument("output_dir", help="Output directory for converted files")
    parser.add_argument(
        "--format",
        dest="output_format",
        choices=["pyspark", "databricks_sql"],
        default="pyspark",
        help="Output format (default: pyspark)",
    )
    parser.add_argument("--catalog", default="main", help="Catalog name (default: main)")
    parser.add_argument("--schema", default="default", help="Schema name (default: default)")

    args = parser.parse_args()

    # Validate input path
    if not os.path.exists(args.input_path):
        print(f"Error: Input path does not exist: {args.input_path}", file=sys.stderr)
        sys.exit(1)

    # Discover files
    files = discover_files(args.input_path, EXTENSIONS)
    if not files:
        print(f"Error: No PL/SQL files found at: {args.input_path}", file=sys.stderr)
        sys.exit(1)

    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)

    output_format = OutputFormat(args.output_format)

    # Set up report
    report = ConversionReport(
        run_id=str(uuid.uuid4())[:8],
        input_path=os.path.abspath(args.input_path),
        output_path=os.path.abspath(args.output_dir),
        output_format=args.output_format,
    )

    print(f"PL/SQL to Databricks Converter")
    print(f"  Input:  {os.path.abspath(args.input_path)}")
    print(f"  Output: {os.path.abspath(args.output_dir)}")
    print(f"  Format: {args.output_format}")
    print(f"  Files:  {len(files)} found")
    print()

    total_units = 0
    success_count = 0
    fail_count = 0

    for filepath in files:
        rel_path = os.path.relpath(filepath, args.input_path) if os.path.isdir(args.input_path) else os.path.basename(filepath)
        source = read_text(filepath)
        file_results = convert_file(source, os.path.basename(filepath), output_format)

        for r in file_results:
            total_units += 1

            # Write output file
            if r["code"]:
                out_filename = r.get("output_filename", r["name"])
                out_path = os.path.join(args.output_dir, out_filename)
                write_text(out_path, r["code"])
                success_count += 1
                status = f"{r['confidence']:.0%}"
            else:
                fail_count += 1
                status = "FAILED"

            print(f"  [{status:>6}] {rel_path} -> {r['name']}")

            # Add to report
            fr = FileReport(
                source_file=rel_path,
                source_type=r.get("source_type", ""),
                object_name=r["name"],
                output_file=r.get("output_filename", r["name"]),
                confidence=r["confidence"],
                warnings=r["warnings"],
                errors=r["errors"],
                line_count_source=source.count("\n") + 1,
                line_count_output=r["code"].count("\n") + 1 if r["code"] else 0,
            )
            report.add(fr)

    # Generate and write HTML report
    report_html = generate_html_report(report)
    report_path = os.path.join(args.output_dir, "conversion_report.html")
    write_text(report_path, report_html)

    # Print summary
    print()
    print(f"Summary")
    print(f"  Total units:     {total_units}")
    print(f"  Successful:      {success_count}")
    print(f"  Failed:          {fail_count}")
    print(f"  Avg confidence:  {report.avg_confidence:.0%}")
    print(f"  Report:          {report_path}")


if __name__ == "__main__":
    main()
