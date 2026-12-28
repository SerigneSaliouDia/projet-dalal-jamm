import csv

from scripts.audit_signs import _snapshot_row, write_snapshot

from dalal_jamm.reports.signs import SIGNS


def test_snapshot_contains_synthetic_id_and_states_only(tmp_path):
    row = _snapshot_row(
        "R0001",
        "MAMMOGRAPHIE BILATERALE\n"
        "Prénom & Nom : Patiente Exemple\n"
        "Sein droit : Présence d'une masse.\n"
        "Sein gauche : Pas de masse.",
    )
    output_path = tmp_path / "signs_snapshot.csv"

    write_snapshot([row], output_path)
    with output_path.open(encoding="utf-8-sig", newline="") as source:
        saved = next(csv.DictReader(source))

    assert saved["report_id"] == "R0001"
    assert saved["masse_droit"] == "1"
    assert saved["masse_gauche"] == "0"
    assert "Patiente" not in output_path.read_text(encoding="utf-8-sig")
    assert all(f"evidence_{sign}" not in saved for sign in SIGNS)


def test_non_bilateral_global_sign_is_not_copied_to_each_side():
    row = _snapshot_row(
        "R0001",
        "MAMMOGRAPHIE BILATERALE\n"
        "Prénom & Nom : Patiente Exemple\n"
        "Conclusion : Présence d'une masse à droite.",
    )

    assert row["masse_droit"] == ""
    assert row["masse_gauche"] == ""
