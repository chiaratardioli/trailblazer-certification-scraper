import logging
from pathlib import Path

import pandas as pd


logger = logging.getLogger("trailblazer_scraper")

PROCESSED_DIR = Path("data/processed")

REQUIRED_FILES = {
    "scrape_status.csv": [
        "profile_id",
        "profile_name",
        "profile_url",
        "overall_status",
        "last_successful_scrape",
    ],
    "all_trailblazer_certifications.csv": [
        "profile_id",
        "certification_key",
    ],
    "profile_summary.csv": [
        "profile_id",
    ],
    "badges.csv": [
        "profile_id",
        "earned_award_id",
    ],
    "superbadges.csv": [
        "profile_id",
        "earned_award_id",
    ],
    "agentblazer.csv": [
        "profile_id",
        "status_name",
        "level",
        "edition",
    ],
    "stamps.csv": [
        "profile_id",
        "reward_id",
    ],
}

DUPLICATE_KEYS = {
    "all_trailblazer_certifications.csv": ["certification_key"],
    "profile_summary.csv": ["profile_id"],
    "badges.csv": ["profile_id", "earned_award_id"],
    "superbadges.csv": ["profile_id", "earned_award_id"],
    "agentblazer.csv": [
        "profile_id",
        "status_name",
        "level",
        "edition",
    ],
    "stamps.csv": ["profile_id", "reward_id"],
}


def validate_exports(profiles_file="input/profiles.csv"):
    """Validate exported files after a scraper run."""

    checks = []

    def report(name, passed, details=""):
        checks.append(passed)
        status = "PASS" if passed else "FAIL"
        logger.info("[%s] %s %s", status, name, details)

    logger.info("")
    logger.info("========== DATA VALIDATION REPORT ==========")

    # Check participant status file
    status_path = PROCESSED_DIR / "scrape_status.csv"

    if not status_path.exists():
        report("Scrape status file exists", False)
        return False

    status_df = pd.read_csv(
        status_path,
        dtype={"profile_id": str},
    )

    profiles_df = pd.read_csv(
        profiles_file,
        dtype={"profile_id": str},
    )

    expected_ids = set(
        profiles_df["profile_id"].dropna().astype(str).str.strip()
    )

    actual_ids = set(
        status_df["profile_id"].dropna().astype(str).str.strip()
    )

    report(
        "Participant count",
        expected_ids == actual_ids,
        f"({len(actual_ids)} found, {len(expected_ids)} expected)",
    )

    # Check participant statuses
    report(
        "No missing participant IDs",
        status_df["profile_id"].notna().all(),
    )

    success_count = (status_df["overall_status"] == "success").sum()
    skipped_count = (status_df["overall_status"] == "skipped").sum()

    report(
        "Participant statuses",
        status_df["overall_status"].isin(
            ["success", "partial", "skipped", "error"]
        ).all(),
        f"({success_count} successful, {skipped_count} skipped)",
    )

    # Participants without URLs must be skipped
    missing_url = (
        profiles_df["profile_url"].fillna("").astype(str).str.strip() == ""
    )

    missing_url_ids = set(
        profiles_df.loc[missing_url, "profile_id"].dropna().astype(str)
    )

    skipped_ids = set(
        status_df.loc[
            status_df["overall_status"] == "skipped",
            "profile_id",
        ].dropna().astype(str)
    )

    report(
        "Participants without URLs are skipped",
        missing_url_ids.issubset(skipped_ids),
        f"({len(missing_url_ids)} participants without URLs)",
    )

    # Check exported files and required columns
    datasets = {}

    for filename, required_columns in REQUIRED_FILES.items():
        path = PROCESSED_DIR / filename

        if not path.exists():
            report(f"{filename} exists", False)
            continue

        df = pd.read_csv(path, dtype={"profile_id": str})
        datasets[filename] = df

        missing_columns = [
            column for column in required_columns
            if column not in df.columns
        ]

        report(
            f"{filename} required columns",
            not missing_columns,
            f"(missing: {missing_columns})" if missing_columns else "",
        )

    # Check duplicate records using the agreed unique keys
    for filename, keys in DUPLICATE_KEYS.items():
        if filename not in datasets:
            continue

        df = datasets[filename]

        if not all(key in df.columns for key in keys):
            continue

        # Only check records with complete identifying keys.
        keyed_df = df.dropna(subset=keys)

        duplicate_count = keyed_df.duplicated(
            subset=keys,
            keep=False,
        ).sum()

        report(
            f"{filename} duplicate check",
            duplicate_count == 0,
            f"({duplicate_count} duplicate rows)",
        )

    passed = all(checks)

    logger.info("--------------------------------------------")
    logger.info(
        "Overall validation result: %s",
        "PASS" if passed else "FAIL",
    )
    logger.info("============================================")

    return passed