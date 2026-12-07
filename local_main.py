import argparse
import csv
import json
import os
from datetime import datetime

from src.core import run_searches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", nargs="+")
    parser.add_argument("--input")
    parser.add_argument("--max-results", type=int, default=10)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args()

    queries = list(args.queries or [])
    if args.input:
        with open(args.input, encoding="utf-8") as file:
            queries += [line.strip() for line in file if line.strip()]
    if not queries:
        queries = [
            value.strip()
            for value in input("Product names (comma separated): ").split(",")
            if value.strip()
        ]
    if not queries:
        print("No queries supplied.")
        return

    rows = run_searches(
        queries,
        max(1, min(args.max_results, 30)),
        max(1, min(args.concurrency, 10)),
        print,
    )

    os.makedirs(args.output_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = os.path.join(args.output_dir, f"shopfinder_{stamp}.json")
    csv_path = os.path.join(args.output_dir, f"shopfinder_{stamp}.csv")

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)

    fields = [
        "query", "store", "product_title", "price", "currency", "product_url",
        "image_url", "payment_gateways_detected", "price_source",
        "price_rank_within_currency",
    ]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            row = dict(row)
            row["payment_gateways_detected"] = ", ".join(
                row.get("payment_gateways_detected") or []
            )
            writer.writerow({key: row.get(key) for key in fields})

    print(f"Done: {len(rows)} results\\nJSON: {json_path}\\nCSV: {csv_path}")
    for row in rows[:10]:
        print(
            f"{row.get('currency') or ''} {row.get('price') or 'N/A'} | "
            f"{row.get('product_title')} | {row.get('product_url')}"
        )


if __name__ == "__main__":
    main()
