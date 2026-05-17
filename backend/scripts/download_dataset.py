"""
Download the public Kaggle dataset `aashinap/tnea-cutoff-dataset-2020-2025` via kagglehub.

Run from repository root:
    cd backend && python -m scripts.download_dataset

Or:
    cd backend && python scripts/download_dataset.py
"""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    try:
        import kagglehub  # type: ignore[import-untyped]
    except ImportError as exc:
        print("Missing dependency: pip install -r scripts/requirements_scripts.txt", file=sys.stderr)
        raise exc

    dataset_slug = "aashinap/tnea-cutoff-dataset-2020-2025"
    path_str = kagglehub.dataset_download(dataset_slug)
    root = Path(path_str).resolve()
    print(f"Dataset downloaded to:\n  {root}")

    csv_files = sorted(root.rglob("*.csv"))
    print(f"\nFound {len(csv_files)} CSV file(s):")
    for csv_path in csv_files:
        print(f"  - {csv_path.relative_to(root)}")


if __name__ == "__main__":
    main()
