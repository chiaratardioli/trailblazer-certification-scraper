from pathlib import Path

import pandas as pd


def merge_dataset(existing_df, new_records, dataset_name):
    """Merge new records into an existing dataset without deleting history."""

    new_df = pd.DataFrame(new_records)

    if existing_df is None or existing_df.empty:
        existing_df = pd.DataFrame()

    if new_df.empty and existing_df.empty:
        return pd.DataFrame()

    # Keep all columns found in either dataset.
    columns = list(dict.fromkeys(
        list(existing_df.columns) + list(new_df.columns)
    ))

    existing_df = existing_df.reindex(columns=columns)
    new_df = new_df.reindex(columns=columns)

    # Define the deduplication key for each dataset.
    key_columns = {
        "profile_summary": ["profile_id"],
        "badges": ["profile_id", "earned_award_id"],
        "superbadges": ["profile_id", "earned_award_id"],
        "agentblazer": [
            "profile_id",
            "status_name",
            "level",
            "edition",
        ],
        "stamps": ["profile_id", "reward_id"],
    }

    keys = key_columns[dataset_name]

    combined = pd.concat(
        [existing_df, new_df],
        ignore_index=True,
    )

    # Only deduplicate records with complete, reliable keys.
    available_keys = [
        column for column in keys
        if column in combined.columns
    ]

    if len(available_keys) != len(keys):
        return combined

    # Normalize key values.
    for column in keys:
        combined[column] = (
            combined[column]
            .astype("string")
            .str.strip()
        )

    valid_key = combined[keys].notna().all(axis=1)

    for column in keys:
        valid_key &= combined[column].ne("")

    keyed_records = combined[valid_key].copy()
    unkeyed_records = combined[~valid_key].copy()

    # Treat blank strings as missing values.
    # This prevents incomplete updates from erasing existing information.
    for column in keyed_records.columns:
        keyed_records[column] = keyed_records[column].map(
            lambda value: (
                pd.NA
                if isinstance(value, str) and not value.strip()
                else value
            )
        )

    # Merge duplicate records field by field.
    # Existing records come first, new records last.
    # Therefore, the latest non-empty value is retained.
    keyed_records = (
        keyed_records
        .groupby(
            keys,
            as_index=False,
            sort=False,
        )
        .last()
    )

    # Preserve records without reliable keys.
    return pd.concat(
        [keyed_records, unkeyed_records],
        ignore_index=True,
    )


def preserve_first_seen_date(existing_df, merged_df):
    """Keep the original first_seen_date for previously known badges."""

    if (
        existing_df.empty
        or merged_df.empty
        or "first_seen_date" not in merged_df.columns
        or "first_seen_date" not in existing_df.columns
    ):
        return merged_df

    key_columns = ["profile_id", "earned_award_id"]

    if not all(column in existing_df.columns for column in key_columns):
        return merged_df

    if not all(column in merged_df.columns for column in key_columns):
        return merged_df

    previous_dates = {}

    for record in existing_df.to_dict("records"):
        profile_id = record.get("profile_id")
        award_id = record.get("earned_award_id")

        if pd.notna(profile_id) and pd.notna(award_id):
            key = (str(profile_id).strip(), str(award_id).strip())
            previous_dates[key] = record.get("first_seen_date")

    for index, record in merged_df.iterrows():
        profile_id = record.get("profile_id")
        award_id = record.get("earned_award_id")

        if pd.notna(profile_id) and pd.notna(award_id):
            key = (str(profile_id).strip(), str(award_id).strip())

            if key in previous_dates:
                merged_df.at[index, "first_seen_date"] = previous_dates[key]

    return merged_df


def export_achievements(
    profile_summaries,
    badges,
    superbadges,
    agentblazer,
    stamps,
    output_dir="data/processed",
):
    """Merge achievement datasets and export CSV files and an Excel workbook."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    datasets = {
        "profile_summary": profile_summaries,
        "badges": badges,
        "superbadges": superbadges,
        "agentblazer": agentblazer,
        "stamps": stamps,
    }

    merged_datasets = {}

    for name, records in datasets.items():

        csv_path = output_path / f"{name}.csv"

        # Read the existing dataset, if available and not empty.
        if csv_path.exists() and csv_path.stat().st_size > 0:
            try:
                existing_df = pd.read_csv(
                    csv_path,
                    dtype={"profile_id": str},
                )
            except pd.errors.EmptyDataError:
                existing_df = pd.DataFrame()
        else:
            existing_df = pd.DataFrame()

        # Merge existing and newly scraped records.
        merged_df = merge_dataset(
            existing_df,
            records,
            name,
        )

        # Preserve the original first-seen date for known badges.
        if name in ("badges", "superbadges"):
            merged_df = preserve_first_seen_date(
                existing_df,
                merged_df,
            )

        # Export the merged dataset.
        merged_df.to_csv(
            csv_path,
            index=False,
            encoding="utf-8-sig",
        )

        merged_datasets[name] = merged_df

        print(
            f"Exported {csv_path} "
            f"({len(merged_df)} records)"
        )

    # Rebuild Excel using the merged datasets.
    excel_path = output_path / "all_trailblazer_achievements.xlsx"

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:

        for name, dataframe in merged_datasets.items():

            sheet_name = name.replace("_", " ").title()

            dataframe.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False,
            )

    print(f"Exported {excel_path}")

    return excel_path