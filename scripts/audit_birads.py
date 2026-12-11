"""Repère les cas BI-RADS à relire sans copier le texte des rapports.

Lit les DOCX du dossier DALAL_REPORTS_DIR et écrit un export synthétique dans data/interim,
avec la correspondance vers les fichiers sources conservée dans data/private.

Usage : python scripts/audit_birads.py
"""

from __future__ import annotations

import csv
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

from dalal_jamm.config import get_paths
from dalal_jamm.reports.reader import read_docx_ordered
from dalal_jamm.reports.sections import fold, is_mammography, split_multiple_reports
from dalal_jamm.utils.fs import extended_path

_MENTION = re.compile(r"\b(?:bi[\s-]?rads?|acr)\b", re.IGNORECASE)
_VALUE_AFTER_MENTION = re.compile(
    r"(?:(?:classe|class(?:e|ee)?|category|categorie)\s*)?(?:[:=]\s*)?"
    r"(?P<value>4[abc]|[0-6]|iv|vi|iii|ii|v|i)\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[a-z]+")
_LATERALITY = re.compile(
    r"\b(?:(?P<side>droit(?:e)?|gauche)|(?P<bilateral>bilater(?:al|ale|ales|aux)))\b",
    re.IGNORECASE,
)
_CONCLUSION_HEADER = re.compile(r"^\s*conclusion\b\s*:?\s*(.*)$", re.IGNORECASE)
_SIGNATURE = re.compile(r"^\s*(?:dr|pr|docteur|professeur|radiologue)\b", re.IGNORECASE)
_SEGMENT_BREAK = re.compile(r"[.;!?\n]")
_ROMAN_VALUES = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6"}
_REVIEW_QUESTIONS = {
    "mention_sans_valeur_lisible": (
        "Confirmer si la conclusion contient une valeur BI-RADS explicite et sa latéralité."
    ),
    "valeurs_divergentes_meme_cote": "Confirmer la valeur BI-RADS retenue pour le côté concerné.",
    "valeurs_multiples_lateralite_ambigue": (
        "Confirmer le côté associé à chaque valeur BI-RADS."
    ),
    "conclusion_absente": "Confirmer si la conclusion ou la valeur BI-RADS est absente.",
}


def _canonical_value(value: str) -> str:
    value = re.sub(r"\s+", "", value).upper()
    return _ROMAN_VALUES.get(value.lower(), value)


def _value_after_mention(text: str, mention: re.Match[str]) -> tuple[str, int] | None:
    start = mention.end()
    end = min(len(text), start + 60)
    next_mention = _MENTION.search(text, start)
    if next_mention is not None:
        end = min(end, next_mention.start())
    segment_break = _SEGMENT_BREAK.search(text, start)
    if segment_break is not None:
        end = min(end, segment_break.start())

    tail = text[start:end]
    match = _VALUE_AFTER_MENTION.search(tail)
    if match is None or len(_WORD.findall(tail[: match.start("value")])) > 6:
        return None
    return _canonical_value(match.group("value")), start + match.start("value")


def _nearest_laterality(text: str, position: int) -> str | None:
    previous_breaks = [match.end() for match in _SEGMENT_BREAK.finditer(text, 0, position)]
    next_break = _SEGMENT_BREAK.search(text, position)
    start = max(previous_breaks, default=0)
    end = next_break.start() if next_break else len(text)
    hints = [
        (
            abs(match.start() - position),
            (
                "bilateral"
                if match.group("bilateral")
                else "right" if match.group("side").lower().startswith("droit") else "left"
            ),
        )
        for match in _LATERALITY.finditer(text, start, end)
    ]
    if not hints:
        return None
    hints.sort()
    if len(hints) > 1 and hints[0][0] == hints[1][0] and hints[0][1] != hints[1][1]:
        return None
    return hints[0][1]


def _conclusion_text(report_text: str) -> str | None:
    lines = report_text.splitlines()
    folded_lines = [fold(line) for line in lines]
    start = next(
        (index for index, line in enumerate(folded_lines) if _CONCLUSION_HEADER.match(line)),
        None,
    )
    if start is None:
        return None

    match = _CONCLUSION_HEADER.match(folded_lines[start])
    assert match is not None
    conclusion = [match.group(1)] if match.group(1) else []
    for line in lines[start + 1 :]:
        if _SIGNATURE.match(fold(line)):
            break
        conclusion.append(line)
    return "\n".join(conclusion).strip()


def audit_report(report_id: str, report_text: str) -> dict[str, str] | None:
    """Retourne une ligne de relecture pour un rapport suspect, sans inclure son texte."""
    text = fold(report_text)
    mentions = list(_MENTION.finditer(text))
    values: list[tuple[str, str | None]] = []
    unparsed = 0

    for mention in mentions:
        parsed = _value_after_mention(text, mention)
        if parsed is None:
            unparsed += 1
            continue
        value, value_position = parsed
        side = _nearest_laterality(text, value_position)
        values.append((value, side))

    reasons: list[str] = []
    if unparsed:
        reasons.append("mention_sans_valeur_lisible")

    by_side: dict[str, set[str]] = defaultdict(set)
    for value, side in values:
        if side is not None:
            by_side[side].add(value)
    if any(len(side_values) > 1 for side_values in by_side.values()):
        reasons.append("valeurs_divergentes_meme_cote")
    unscoped_values = {value for value, side in values if side is None}
    if unscoped_values and len({value for value, _ in values}) > 1:
        reasons.append("valeurs_multiples_lateralite_ambigue")

    if not reasons:
        return None
    return {
        "report_id": report_id,
        "reasons": ";".join(reasons),
        "birads_values": ";".join(value for value, _ in values),
        "mention_count": str(len(mentions)),
    }


def _missing_conclusion(report_id: str) -> dict[str, str]:
    return {
        "report_id": report_id,
        "reasons": "conclusion_absente",
        "birads_values": "",
        "mention_count": "0",
    }


def build_radiologist_review(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    review = []
    for row in rows:
        reasons = row["reasons"].split(";")
        unknown = set(reasons) - _REVIEW_QUESTIONS.keys()
        if unknown:
            raise ValueError(f"Motifs de relecture non gérés : {', '.join(sorted(unknown))}")
        review.append(
            {
                "report_id": row["report_id"],
                "reason": row["reasons"],
                "question": " ".join(_REVIEW_QUESTIONS[reason] for reason in reasons),
                "validation_status": "à valider",
            }
        )
    return review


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


def main() -> None:
    paths = get_paths()
    reports = _list_docx(paths.reports)
    rows: list[dict[str, str]] = []
    lookup: list[dict[str, str]] = []
    errors: Counter[str] = Counter()
    mammography_count = 0
    non_mammography_count = 0
    report_index = 0

    for relative_path, file_path in reports:
        try:
            text = read_docx_ordered(file_path)
        except Exception as error:  # noqa: BLE001 - record only the exception type, never its PHI path
            errors[type(error).__name__] += 1
            continue

        for block_index, block in enumerate(split_multiple_reports(text), start=1):
            report_index += 1
            if not is_mammography(block):
                non_mammography_count += 1
                continue
            mammography_count += 1
            report_id = f"R{report_index:04d}"
            lookup.append(
                {"report_id": report_id, "file": relative_path, "block_index": str(block_index)}
            )
            conclusion = _conclusion_text(block)
            candidate = (
                audit_report(report_id, conclusion)
                if conclusion is not None
                else _missing_conclusion(report_id)
            )
            if candidate is not None:
                rows.append(candidate)

    paths.interim.mkdir(parents=True, exist_ok=True)
    paths.private.mkdir(parents=True, exist_ok=True)
    destination = paths.interim / "birads_audit.csv"
    with destination.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=("report_id", "reasons", "birads_values", "mention_count")
        )
        writer.writeheader()
        writer.writerows(rows)

    review_path = paths.interim / "birads_radiologist_review.csv"
    with review_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=("report_id", "reason", "question", "validation_status")
        )
        writer.writeheader()
        writer.writerows(build_radiologist_review(rows))

    lookup_path = paths.private / "birads_audit_lookup.csv"
    with lookup_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=("report_id", "file", "block_index"))
        writer.writeheader()
        writer.writerows(lookup)

    print(f"Fichiers DOCX trouvés : {len(reports)}")
    print(f"Mammographies auditées : {mammography_count}")
    print(f"Autres comptes rendus ignorés : {non_mammography_count}")
    print(f"Fichiers illisibles : {sum(errors.values())} {dict(errors)}")
    print(f"Cas à relire : {len(rows)}")
    print(f"Export synthétique : data/interim/{destination.name}")
    print(f"Table de validation : data/interim/{review_path.name}")
    print(f"Correspondance privée : data/private/{lookup_path.name}")


if __name__ == "__main__":
    main()
