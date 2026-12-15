"""Genera data/raw/ventas.csv y data/raw/ventas_errores.json.

Uso: uv run python scripts/generate_data.py [--orders 3000] [--seed 42]
"""

import argparse
import json
from pathlib import Path

from sales_intelligence.synthetic import generate_sales

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera un dataset de ventas con errores a propósito.")
    parser.add_argument("--orders", type=int, default=3000, help="cantidad de pedidos (default: 3000)")
    parser.add_argument("--seed", type=int, default=42, help="semilla para que el resultado sea reproducible")
    args = parser.parse_args()

    df, report = generate_sales(n_orders=args.orders, seed=args.seed)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = RAW_DIR / "ventas.csv"
    report_path = RAW_DIR / "ventas_errores.json"
    df.to_csv(csv_path, index=False)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Dataset: {csv_path} ({report['rows']} filas)")
    print(f"Errores inyectados: {report_path}")
    for kind, count in report.items():
        if kind != "rows":
            print(f"  {kind}: {count}")


if __name__ == "__main__":
    main()
