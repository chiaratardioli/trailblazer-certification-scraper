import pandas as pd

from src import validator


def create_test_data(tmp_path):
    """Create temporary CSV files for validator tests."""

    processed_dir = tmp_path / "processed"
    processed_dir.mkdir()

    profiles_file = tmp_path / "profiles.csv"

    profiles = pd.DataFrame([
        {
            "profile_id": "001ABC",
            "profile_name": "Participant One",
            "profile_url": "https://trailblazer.me/id/one",
        },
        {
            "profile_id": "001DEF",
            "profile_name": "Participant Two",
            "profile_url": "",
        },
    ])

    profiles.to_csv(profiles_file, index=False)

    status = pd.DataFrame([
        {
            "profile_id": "001ABC",
            "profile_name": "Participant One",
            "profile_url": "https://trailblazer.me/id/one",
            "overall_status": "success",
            "last_successful_scrape": "2026-12-29",
        },
        {
            "profile_id": "001DEF",
            "profile_name": "Participant Two",
            "profile_url": "",
            "overall_status": "skipped",
            "last_successful_scrape": "",
        },
    ])

    status.to_csv(processed_dir / "scrape_status.csv", index=False)

    datasets = {
        "all_trailblazer_certifications.csv": {
            "profile_id": ["001ABC"],
            "certification_key": ["cert001"],
        },
        "profile_summary.csv": {
            "profile_id": ["001ABC"],
        },
        "badges.csv": {
            "profile_id": ["001ABC"],
            "earned_award_id": ["badge001"],
        },
        "superbadges.csv": {
            "profile_id": ["001ABC"],
            "earned_award_id": ["super001"],
        },
        "agentblazer.csv": {
            "profile_id": ["001ABC"],
            "status_name": ["Agentblazer"],
            "level": ["Champion"],
            "edition": ["2026"],
        },
        "stamps.csv": {
            "profile_id": ["001ABC"],
            "reward_id": ["stamp001"],
        },
    }

    for filename, data in datasets.items():
        pd.DataFrame(data).to_csv(
            processed_dir / filename,
            index=False,
        )

    return processed_dir, profiles_file


def configure_validator(monkeypatch, processed_dir):
    monkeypatch.setattr(
        validator,
        "PROCESSED_DIR",
        processed_dir,
    )


def test_valid_data_passes(tmp_path, monkeypatch):
    processed_dir, profiles_file = create_test_data(tmp_path)
    configure_validator(monkeypatch, processed_dir)

    assert validator.validate_exports(str(profiles_file)) is True


def test_missing_participant_fails(tmp_path, monkeypatch):
    processed_dir, profiles_file = create_test_data(tmp_path)
    configure_validator(monkeypatch, processed_dir)

    status_file = processed_dir / "scrape_status.csv"
    status = pd.read_csv(status_file, dtype={"profile_id": str})

    status = status[status["profile_id"] != "001ABC"]
    status.to_csv(status_file, index=False)

    assert validator.validate_exports(str(profiles_file)) is False


def test_missing_export_file_fails(tmp_path, monkeypatch):
    processed_dir, profiles_file = create_test_data(tmp_path)
    configure_validator(monkeypatch, processed_dir)

    (processed_dir / "badges.csv").unlink()

    assert validator.validate_exports(str(profiles_file)) is False


def test_missing_required_column_fails(tmp_path, monkeypatch):
    processed_dir, profiles_file = create_test_data(tmp_path)
    configure_validator(monkeypatch, processed_dir)

    badges_file = processed_dir / "badges.csv"

    pd.DataFrame({
        "profile_id": ["001ABC"],
    }).to_csv(badges_file, index=False)

    assert validator.validate_exports(str(profiles_file)) is False


def test_duplicate_records_fail(tmp_path, monkeypatch):
    processed_dir, profiles_file = create_test_data(tmp_path)
    configure_validator(monkeypatch, processed_dir)

    badges_file = processed_dir / "badges.csv"

    pd.DataFrame({
        "profile_id": ["001ABC", "001ABC"],
        "earned_award_id": ["badge001", "badge001"],
    }).to_csv(badges_file, index=False)

    assert validator.validate_exports(str(profiles_file)) is False


def test_participant_without_url_must_be_skipped(
    tmp_path,
    monkeypatch,
):
    processed_dir, profiles_file = create_test_data(tmp_path)
    configure_validator(monkeypatch, processed_dir)

    status_file = processed_dir / "scrape_status.csv"
    status = pd.read_csv(status_file, dtype={"profile_id": str})

    status.loc[
        status["profile_id"] == "001DEF",
        "overall_status",
    ] = "success"

    status.to_csv(status_file, index=False)

    assert validator.validate_exports(str(profiles_file)) is False