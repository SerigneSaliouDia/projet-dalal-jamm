"""Create a local, anonymized snapshot of current sign extraction on mammography reports.

The output contains synthetic report IDs and extracted states only. It is not a historical
regression comparison and contains no source text or evidence phrases.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

from dalal_jamm.config import get_paths
from dalal_jamm.reports.reader import read_docx_ordered
from dalal_jamm.reports.sections import fold, is_mammography, split_multiple_reports, split_sections
from dalal_jamm.reports.signs import SIGNS, extract_signs
from dalal_jamm.utils.fs import extended_path

_SIDES = ("droit", "gauche")
_COLUMNS = ["report_id"] + [
    f"{sign}_{side}" for sign in SIGNS for side in _SIDES
]


def _list_docx(reports_dir: Path) -> list[tuple[str, Path]]:
    root = extended_path(reports_dir)
    if not os.path.isdir(root):
        raise FileNotFoundError("Dossier de rapports introuvable (vérifiez DALAL_REPORTS_DIR).")

    files: list[tuple[str, Path]] = []

    def raise_walk_error(error: OSError) -> None:
        raise error

    for current, _, names in os.walk(root, onerror=raise_walk_error):
        for name in names:
            if name.lower().endswith(".docx") and not name.startswith("~$"):
                full_path = os.path.join(current, name)
                relative_path = os.path.relpath(full_path, root)
                files.append((relative_path, Path(full_path)))
    return sorted(files, key=lambda item: item[0].casefold())


def _snapshot_row(report_id: str, report_text: str) -> dict[str, str]:
    sections = split_sections(fold(report_text))
    extracted = extract_signs(sections)
    row = {"report_id": report_id}
    for sign in SIGNS:
        for side in _SIDES:
            value = extracted[f"{sign}_{side}"]
            row[f"{sign}_{side}"] = "" if value is None else str(value)
    return row


def build_snapshot(reports_dir: Path) -> list[dict[str, str]]:
    """Extract a stable row order over mammography reports without retaining their source text."""
    rows: list[dict[str, str]] = []
    for _, file_path in _list_docx(reports_dir):
        text = read_docx_ordered(file_path)
        for block in split_multiple_reports(text):
            if not is_mammography(block):
                continue
            rows.append(_snapshot_row(f"R{len(rows) + 1:04d}", block))
    return rows


def write_snapshot(rows: list[dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(output, fieldnames=_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    paths = get_paths()
    rows = build_snapshot(paths.reports)
    output_path = paths.interim / "signs_snapshot.csv"
    write_snapshot(rows, output_path)
    print(f"Rapports mammographiques traités : {len(rows)}")
    print("Instantané local écrit dans data/interim/signs_snapshot.csv (sans texte source).")
    print("Ce fichier est une référence future, pas une comparaison historique.")


if __name__ == "__main__":
    main()
