import pandas as pd

from src.status_exporter import export_scrape_status


def make_status(profile_id, **overrides):
    record = {
        "profile_id": profile_id,
        "profile_name": "Test Participant",
        "profile_url": "https://example.com/profile",
        "last_attempt_at": "2026-12-29T10:00:00",
        "last_successful_scrape": None,
        "certifications_status": "success",
        "rank_status": "success",
        "badges_status": "success",
        "agentblazer_status": "success",
        "stamps_status": "success",
        "overall_status": "success",
    }

    record.update(overrides)
    return record


def test_export_creates_status_csv(tmp_path):
    records = [make_status("001ABC")]

    csv_path = export_scrape_status(records, tmp_path)

    assert csv_path.exists()
    assert csv_path.name == "scrape_status.csv"

    df = pd.read_csv(csv_path, dtype={"profile_id": str})

    assert len(df) == 1
    assert df.iloc[0]["profile_id"] == "001ABC"


def test_export_preserves_participants_not_in_latest_run(tmp_path):
    export_scrape_status(
        [
            make_status("001ABC"),
            make_status("001DEF"),
        ],
        tmp_path,
    )

    export_scrape_status(
        [make_status("001ABC")],
        tmp_path,
    )

    df = pd.read_csv(
        tmp_path / "scrape_status.csv",
        dtype={"profile_id": str},
    )

    assert set(df["profile_id"]) == {"001ABC", "001DEF"}


def test_export_preserves_last_success_after_failure(tmp_path):
    previous_record = make_status(
        "001ABC",
        last_successful_scrape="2026-12-20T10:00:00",
    )

    pd.DataFrame([previous_record]).to_csv(
        tmp_path / "scrape_status.csv",
        index=False,
    )

    failed_record = make_status(
        "001ABC",
        certifications_status="error",
        rank_status="error",
        badges_status="error",
        agentblazer_status="error",
        stamps_status="error",
        overall_status="error",
    )

    export_scrape_status([failed_record], tmp_path)

    df = pd.read_csv(tmp_path / "scrape_status.csv")

    assert (
        df.iloc[0]["last_successful_scrape"]
        == "2026-12-20T10:00:00"
    )


def test_export_updates_last_success_after_success(tmp_path):
    export_scrape_status(
        [make_status("001ABC")],
        tmp_path,
    )

    df = pd.read_csv(tmp_path / "scrape_status.csv")

    assert pd.notna(df.iloc[0]["last_successful_scrape"])


def test_export_preserves_success_timestamp_when_skipped(tmp_path):
    previous_record = make_status(
        "001ABC",
        last_successful_scrape="2026-12-20T10:00:00",
    )

    pd.DataFrame([previous_record]).to_csv(
        tmp_path / "scrape_status.csv",
        index=False,
    )

    skipped_record = make_status(
        "001ABC",
        certifications_status="skipped",
        rank_status="skipped",
        badges_status="skipped",
        agentblazer_status="skipped",
        stamps_status="skipped",
        overall_status="skipped",
    )

    export_scrape_status([skipped_record], tmp_path)

    df = pd.read_csv(tmp_path / "scrape_status.csv")

    assert (
        df.iloc[0]["last_successful_scrape"]
        == "2026-12-20T10:00:00"
    )