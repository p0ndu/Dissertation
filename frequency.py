import pandas as pd
import json

UNWANTED_COLS = {
    "counter",
    "id",
    "creationDate",
    "updateDate",
    "endDate",
    "hostHttp",
    "connectionHttp",
    "IEDataJS",
    "octaneScore",
    "sunspiderTime",
    "browserVersion",
}

FREQ_TABLE_PATH = "data/frequency_tables.json"
DATASET_PATH = "data/snapshot_dataset.csv"


def build_frequency_table(dataset: pd.DataFrame) -> dict:
    return {
        col: dataset[col].value_counts().to_dict()
        for col in dataset.columns
        if col not in UNWANTED_COLS
    }


def save_frequency_table(freq_table: dict, path: str = FREQ_TABLE_PATH) -> None:
    with open(path, "w") as f:
        json.dump(freq_table, f, indent=2)


def load_frequency_table(path: str = FREQ_TABLE_PATH) -> dict:
    with open(path) as f:
        return json.load(f)


if __name__ == "__main__":
    dataset = pd.read_csv(DATASET_PATH)
    freq_table = build_frequency_table(dataset)
    save_frequency_table(freq_table)
    print(f"Built frequency table for {len(freq_table)} attributes")
