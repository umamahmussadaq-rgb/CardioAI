
import ast
from pathlib import Path

import pandas as pd
import wfdb


class PTBXLDataset:

    def __init__(self, sampling_rate=500):

        # Locate the main CardioAI project folder
        project_root = Path(__file__).resolve().parents[3]

        self.dataset_path = (
            project_root / "data" / "ptb-xl"
        )

        self.sampling_rate = sampling_rate

        if sampling_rate == 500:
            self.filename_column = "filename_hr"
        elif sampling_rate == 100:
            self.filename_column = "filename_lr"
        else:
            raise ValueError("Use 100 or 500 Hz.")

        self.metadata_path = (
            self.dataset_path / "ptbxl_database.csv"
        )

        if not self.metadata_path.exists():
            raise FileNotFoundError(
                f"Dataset metadata not found: {self.metadata_path}"
            )

        self.metadata = pd.read_csv(self.metadata_path)
    def get_metadata(self):
         return self.metadata

    def get_record_count(self):
        return len(self.metadata)

    def get_record(self, index=0):

        if index < 0 or index >= len(self.metadata):
            raise IndexError("Invalid ECG record index.")

        row = self.metadata.iloc[index]

        relative_path = row[self.filename_column]

        record_path = self.dataset_path / relative_path

        signal, fields = wfdb.rdsamp(str(record_path))

        labels = ast.literal_eval(row["scp_codes"])

        return {
            "signal": signal,
            "sampling_rate": fields["fs"],
            "lead_names": fields["sig_name"],
            "labels": labels,
            "record_id": row["ecg_id"]
        }


if __name__ == "__main__":

    dataset = PTBXLDataset(sampling_rate=500)

    print("\nPTB-XL DATASET LOADED")
    print("---------------------")

    print("Total recordings:", dataset.get_record_count())

    record = dataset.get_record(index=0)

    print("Record ID:", record["record_id"])
    print("Sampling rate:", record["sampling_rate"], "Hz")
    print("Signal shape:", record["signal"].shape)
    print("Number of leads:", len(record["lead_names"]))
    print("Lead names:", record["lead_names"])
    print("Diagnostic labels:", record["labels"])

