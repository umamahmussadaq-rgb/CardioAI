"""PTB-XL loader with local-first and PhysioNet on-demand access.

The full PTB-XL waveform archive is not stored in this Git repository.
On Streamlit Cloud, metadata is read from PhysioNet and individual
waveforms are fetched only when a record is selected.
"""
import ast
from pathlib import Path

import pandas as pd
import wfdb


PTBXL_VERSION = "1.0.3"
PTBXL_PN_DIR = f"ptb-xl/{PTBXL_VERSION}"
PTBXL_METADATA_URL = (
    f"https://physionet.org/files/ptb-xl/{PTBXL_VERSION}/ptbxl_database.csv"
)


class PTBXLDataset:
    def __init__(self, sampling_rate=500):
        self.project_root = Path(__file__).resolve().parents[3]
        self.dataset_path = self.project_root / "data" / "ptb-xl"
        self.sampling_rate = sampling_rate

        if sampling_rate == 500:
            self.filename_column = "filename_hr"
        elif sampling_rate == 100:
            self.filename_column = "filename_lr"
        else:
            raise ValueError("Use 100 or 500 Hz.")

        self.metadata_path = self.dataset_path / "ptbxl_database.csv"

        # Prefer a local copy when available; otherwise use PhysioNet.
        if self.metadata_path.exists():
            self.metadata = pd.read_csv(self.metadata_path)
            self.remote = False
        else:
            self.metadata = pd.read_csv(PTBXL_METADATA_URL)
            self.remote = True

    def get_metadata(self):
        return self.metadata

    def get_record_count(self):
        return len(self.metadata)

    def get_record(self, index=0):
        if index < 0 or index >= len(self.metadata):
            raise IndexError("Invalid ECG record index.")

        row = self.metadata.iloc[index]
        relative_path = str(row[self.filename_column]).replace("\\", "/")
        record_path = self.dataset_path / relative_path

        if record_path.with_suffix(".hea").exists():
            signal, fields = wfdb.rdsamp(str(record_path))
        else:
            # Fetch only the selected waveform from PhysioNet.
            signal, fields = wfdb.rdsamp(
                relative_path,
                pn_dir=PTBXL_PN_DIR,
            )

        labels = ast.literal_eval(row["scp_codes"])

        return {
            "signal": signal,
            "sampling_rate": fields["fs"],
            "lead_names": fields["sig_name"],
            "labels": labels,
            "record_id": row["ecg_id"],
        }


if __name__ == "__main__":
    dataset = PTBXLDataset(sampling_rate=500)
    print("\nPTB-XL DATASET LOADED")
    print("---------------------")
    print("Total recordings:", dataset.get_record_count())
    print("Data source:", "PhysioNet (on-demand)" if dataset.remote else "Local")
    record = dataset.get_record(index=0)
    print("Record ID:", record["record_id"])
    print("Sampling rate:", record["sampling_rate"], "Hz")
    print("Signal shape:", record["signal"].shape)
    print("Number of leads:", len(record["lead_names"]))
    print("Lead names:", record["lead_names"])
    print("Diagnostic labels:", record["labels"])
