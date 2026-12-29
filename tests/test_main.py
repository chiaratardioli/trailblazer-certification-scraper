
import pandas as pd
import pytest

import main


def create_profiles_file(tmp_path, records):
    profiles_file = tmp_path / "profiles.csv"
    pd.DataFrame(records).to_csv(profiles_file, index=False)
    return profiles_file


def test_load_profiles_reads_multiple_profiles(tmp_path, monkeypatch):
    profiles_file = create_profiles_file(
        tmp_path,
        [
            {
                "profile_id": "001000000000001",
                "profile_name": "Participant One",
                "profile_url": "https://www.salesforce.com/trailblazer/participantone",
            },
            {
                "profile_id": "001000000000002",
                "profile_name": "Participant Two",
                "profile_url": "https://www.salesforce.com/trailblazer/participanttwo",
            },
        ],
    )

    monkeypatch.setattr(main, "PROFILES_FILE", str(profiles_file))

    profiles = main.load_profiles()

    assert len(profiles) == 2
    assert profiles[0]["profile_id"] == "001000000000001"
    assert profiles[0]["profile_name"] == "Participant One"
    assert profiles[1]["profile_id"] == "001000000000002"
    assert profiles[1]["profile_name"] == "Participant Two"


def test_load_profiles_preserves_profile_id_as_string(
    tmp_path, monkeypatch
):
    profiles_file = create_profiles_file(
        tmp_path,
        [
            {
                "profile_id": "001000000000001",
                "profile_name": "Participant One",
                "profile_url": "https://example.com/profile",
            }
        ],
    )

    monkeypatch.setattr(main, "PROFILES_FILE", str(profiles_file))

    profiles = main.load_profiles()

    assert isinstance(profiles[0]["profile_id"], str)
    assert profiles[0]["profile_id"] == "001000000000001"


def test_load_profiles_rejects_missing_columns(
    tmp_path, monkeypatch
):
    profiles_file = create_profiles_file(
        tmp_path,
        [
            {"profile_name": "Participant One"}
        ],
    )

    monkeypatch.setattr(main, "PROFILES_FILE", str(profiles_file))

    with pytest.raises(ValueError, match="profile_id"):
        main.load_profiles()


def test_load_profiles_ignores_empty_rows(
    tmp_path, monkeypatch
):
    profiles_file = create_profiles_file(
        tmp_path,
        [
            {
                "profile_id": "001000000000001",
                "profile_name": "Participant One",
                "profile_url": "https://example.com/profile",
            },
            {
                "profile_id": "001000000000002",
                "profile_name": "",
                "profile_url": "https://example.com/another",
            },
        ],
    )

    monkeypatch.setattr(main, "PROFILES_FILE", str(profiles_file))

    profiles = main.load_profiles()

    assert len(profiles) == 1
    assert profiles[0]["profile_name"] == "Participant One"


def test_load_profiles_keeps_participant_with_blank_url(
    tmp_path, monkeypatch
):
    profiles_file = create_profiles_file(
        tmp_path,
        [
            {
                "profile_id": "001000000000001",
                "profile_name": "Participant Without URL",
                "profile_url": "",
            }
        ],
    )

    monkeypatch.setattr(main, "PROFILES_FILE", str(profiles_file))

    profiles = main.load_profiles()

    assert len(profiles) == 1
    assert profiles[0]["profile_id"] == "001000000000001"
    assert profiles[0]["profile_name"] == "Participant Without URL"
    assert profiles[0]["profile_url"] == ""


def test_load_profiles_converts_missing_url_to_empty_string(
    tmp_path, monkeypatch
):
    profiles_file = create_profiles_file(
        tmp_path,
        [
            {
                "profile_id": "001000000000001",
                "profile_name": "Participant Without URL",
                "profile_url": None,
            }
        ],
    )

    monkeypatch.setattr(main, "PROFILES_FILE", str(profiles_file))

    profiles = main.load_profiles()

    assert len(profiles) == 1
    assert profiles[0]["profile_url"] == ""


def test_load_profiles_ignores_whitespace_values(
    tmp_path, monkeypatch
):
    profiles_file = create_profiles_file(
        tmp_path,
        [
            {
                "profile_id": "001000000000001",
                "profile_name": "   ",
                "profile_url": "https://example.com/profile",
            },
            {
                "profile_id": "001000000000002",
                "profile_name": "Participant Two",
                "profile_url": "   ",
            },
        ],
    )

    monkeypatch.setattr(main, "PROFILES_FILE", str(profiles_file))

    profiles = main.load_profiles()

    assert len(profiles) == 1
    assert profiles[0]["profile_id"] == "001000000000002"
    assert profiles[0]["profile_name"] == "Participant Two"
    assert profiles[0]["profile_url"] == ""


def test_load_profiles_rejects_missing_file(
    tmp_path, monkeypatch
):
    missing_file = tmp_path / "missing_profiles.csv"

    monkeypatch.setattr(main, "PROFILES_FILE", str(missing_file))

    with pytest.raises(FileNotFoundError, match="Profiles CSV not found"):
        main.load_profiles()
