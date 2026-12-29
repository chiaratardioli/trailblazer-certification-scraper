
from pathlib import Path
from datetime import datetime

import pandas as pd


STATUS_COLUMNS = [
    "profile_id",
    "profile_name",
    "profile_url",
    "last_attempt_at",
    "last_successful_scrape",
    "certifications_status",
    "rank_status",
    "badges_status",
    "agentblazer_status",
    "stamps_status",
    "overall_status",
]


def export_scrape_status(records, output_dir="data/processed"):
    """
    Merge the latest participant scrape statuses with the existing CSV.

    Participants not included in the current run are preserved.
    A failed scrape does not erase the previous successful scrape timestamp.
    """

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    csv_path = output_path / "scrape_status.csv"

    # Load previous status records, if available.
    if csv_path.exists():
        existing_df = pd.read_csv(
            csv_path,
            dtype={"profile_id": str},
        )
    else:
        existing_df = pd.DataFrame(columns=STATUS_COLUMNS)

    # Ensure all expected columns exist.
    for column in STATUS_COLUMNS:
        if column not in existing_df.columns:
            existing_df[column] = pd.NA

    existing_df = existing_df[STATUS_COLUMNS]

    # Convert existing records into a lookup by stable participant ID.
    existing_records = {}

    for record in existing_df.to_dict("records"):
        profile_id = record.get("profile_id")

        if pd.notna(profile_id):
            existing_records[str(profile_id).strip()] = record

    # Process the latest results.
    for new_record in records:
        profile_id = str(new_record["profile_id"]).strip()

        previous = existing_records.get(profile_id, {})

        updated = {
            column: new_record.get(column, previous.get(column))
            for column in STATUS_COLUMNS
        }

        # Preserve the last successful scrape if every endpoint failed.
        endpoint_columns = [
            "certifications_status",
            "rank_status",
            "badges_status",
            "agentblazer_status",
            "stamps_status",
        ]

        had_success = any(
            new_record.get(column) in ("success", "empty")
            for column in endpoint_columns
        )

        if had_success:
            updated["last_successful_scrape"] = datetime.now().astimezone().isoformat(
                timespec="seconds"
            )
        else:
            updated["last_successful_scrape"] = previous.get(
                "last_successful_scrape"
            )

        existing_records[profile_id] = updated

    # Preserve participants who were not included in this run.
    final_df = pd.DataFrame(
        list(existing_records.values()),
        columns=STATUS_COLUMNS,
    )

    final_df = final_df.sort_values(
        by="profile_name",
        na_position="last",
    )

    final_df.to_csv(
        csv_path,
        index=False,
        encoding="utf-8-sig",
    )

    return csv_path
