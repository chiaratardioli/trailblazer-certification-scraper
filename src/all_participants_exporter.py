from pathlib import Path

import pandas as pd


PARTICIPANT_COLUMNS = [
    "profile_id",
    "profile_name",
    "profile_url",
    "cohort",
    "country",
    "email",
    "participant_status",
    "last_attempt_at",
    "last_successful_scrape",
    "certifications_status",
    "rank_status",
    "badges_status",
    "agentblazer_status",
    "stamps_status",
    "overall_status",
]


def is_valid_value(value):
    """Check that a value is not missing or empty."""

    if pd.isna(value):
        return False

    return str(value).strip().lower() not in (
        "",
        "none",
        "nan",
        "nat",
    )


def export_all_participants(
    profiles_file="input/profiles.csv",
    status_file="data/processed/scrape_status.csv",
    output_dir="data/processed",
):
    """Maintain a complete historical participant master list."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    output_file = output_path / "all_participants.csv"

    # Load existing participant records.
    if output_file.exists():
        existing_df = pd.read_csv(
            output_file,
            dtype={"profile_id": str},
            encoding="utf-8-sig",
        )
    else:
        existing_df = pd.DataFrame()

    # Load current participant input.
    if Path(profiles_file).exists():
        profiles_df = pd.read_csv(
            profiles_file,
            dtype=str,
            encoding="utf-8-sig",
        )
    else:
        profiles_df = pd.DataFrame()

    # Load scraper status records.
    if Path(status_file).exists():
        status_df = pd.read_csv(
            status_file,
            dtype={"profile_id": str},
            encoding="utf-8-sig",
        )
    else:
        status_df = pd.DataFrame()

    # Rename programme status to distinguish it from scrape status.
    if "status" in profiles_df.columns:
        profiles_df = profiles_df.rename(
            columns={"status": "participant_status"}
        )

    # Keep only relevant participant fields.
    source_frames = [
        existing_df,
        profiles_df,
        status_df,
    ]

    participants = {}

    # Merge records using stable participant IDs.
    for dataframe in source_frames:

        if dataframe.empty or "profile_id" not in dataframe.columns:
            continue

        for record in dataframe.to_dict("records"):

            profile_id = record.get("profile_id")

            if not is_valid_value(profile_id):
                continue

            profile_id = str(profile_id).strip()

            if profile_id not in participants:
                participants[profile_id] = {
                    "profile_id": profile_id
                }

            participant = participants[profile_id]

            for column in PARTICIPANT_COLUMNS:

                value = record.get(column)

                if is_valid_value(value):
                    participant[column] = value

    # Create final dataset.
    final_df = pd.DataFrame(
        list(participants.values())
    )

    for column in PARTICIPANT_COLUMNS:
        if column not in final_df.columns:
            final_df[column] = pd.NA

    final_df = final_df[PARTICIPANT_COLUMNS]

    final_df = final_df.sort_values(
        by="profile_name",
        na_position="last",
    ).reset_index(drop=True)

    # Export consolidated participant list.
    final_df.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig",
    )

    print("\nAll participants export completed!")
    print("Total participants:", len(final_df))
    print("File:", output_file)

    return output_file