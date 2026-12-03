import pandas as pd
import pytest

from dalal_jamm.linking.coverage import coverage_report, sample_matches_for_review


def test_coverage_reports_unlinked_and_multiple_matches():
    matches = pd.DataFrame(
        [
            {"report_id": "R1", "exam_id": "E1"},
            {"report_id": "R2", "exam_id": "E1"},
            {"report_id": "R2", "exam_id": "E2"},
            {"report_id": "R2", "exam_id": "E2"},
        ]
    )

    result = coverage_report(matches, ["R1", "R2", "R3"], ["E1", "E2", "E3"])

    assert result == {
        "n_reports": 3,
        "n_exams": 3,
        "n_links": 3,
        "reports_without_exam": ["R3"],
        "exams_without_report": ["E3"],
        "multiple_exams_per_report": {"R2": ["E1", "E2"]},
        "multiple_reports_per_exam": {"E1": ["R1", "R2"]},
        "n_reports_without_exam": 1,
        "n_exams_without_report": 1,
        "n_reports_with_multiple_exams": 1,
        "n_exams_with_multiple_reports": 1,
    }


def test_coverage_handles_empty_matches():
    result = coverage_report(pd.DataFrame(columns=["report_id", "exam_id"]), ["R1"], ["E1"])

    assert result["reports_without_exam"] == ["R1"]
    assert result["exams_without_report"] == ["E1"]
    assert result["n_links"] == 0


@pytest.mark.parametrize(
    ("matches", "report_ids", "exam_ids", "message"),
    [
        (pd.DataFrame({"report_id": ["R1"]}), ["R1"], ["E1"], "Colonnes manquantes"),
        (
            pd.DataFrame([{"report_id": "UNKNOWN", "exam_id": "E1"}]),
            ["R1"],
            ["E1"],
            "absents des inventaires",
        ),
        (
            pd.DataFrame([{"report_id": "R1", "exam_id": None}]),
            ["R1"],
            ["E1"],
            "identifiant.*vide",
        ),
    ],
)
def test_coverage_rejects_invalid_inputs(matches, report_ids, exam_ids, message):
    with pytest.raises(ValueError, match=message):
        coverage_report(matches, report_ids, exam_ids)


def test_coverage_rejects_duplicate_inventory_ids():
    matches = pd.DataFrame(columns=["report_id", "exam_id"])

    with pytest.raises(ValueError, match="identifiants en double"):
        coverage_report(matches, ["R1", "R1"], ["E1"])


def test_review_sample_is_reproducible_and_has_verdict_fields():
    matches = pd.DataFrame(
        [{"report_id": f"R{i}", "exam_id": f"E{i}"} for i in range(40)]
        + [{"report_id": "R0", "exam_id": "E0"}]
    )

    sample = sample_matches_for_review(matches)
    repeated = sample_matches_for_review(matches)

    assert len(sample) == 30
    pd.testing.assert_frame_equal(sample, repeated)
    assert sample["review_verdict"].eq("").all()
    assert sample["review_notes"].eq("").all()


def test_review_sample_returns_all_pairs_when_fewer_than_requested():
    matches = pd.DataFrame([{"report_id": "R1", "exam_id": "E1"}])

    sample = sample_matches_for_review(matches)

    assert len(sample) == 1
    assert list(sample.columns) == ["report_id", "exam_id", "review_verdict", "review_notes"]


def test_review_sample_rejects_non_positive_size():
    matches = pd.DataFrame(columns=["report_id", "exam_id"])

    with pytest.raises(ValueError, match="entier positif"):
        sample_matches_for_review(matches, sample_size=0)
