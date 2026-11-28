"""
The present code is developed during a contest called « HI!CKATHON » organized at the
request of HEC Paris and Institut Polytechnique de Paris, in the context of the
Hi ! PARIS Center.

Convert the raw CSV files into Parquet files for fast loading.

For each dataset <name>, writes:
- data/<name>_features.parquet : every column except the raw text
- data/<name>_text.parquet     : id + clean_text
"""
import os

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

DATASETS = {
    "train": "data/x_train_final.csv",
    "test": "data/x_test_final.csv",
    "italia": "data/x_Italia.csv",
}


def convert(name: str, src: str, chunksize: int = 100_000) -> None:
    """Stream a CSV in chunks and write its features and text to Parquet."""
    feat_writer = text_writer = None
    offset = 0
    for chunk in pd.read_csv(src, chunksize=chunksize):
        if "id" not in chunk:  # x_Italia has no id: build a local one
            chunk.insert(0, "id", range(offset, offset + len(chunk)))
        if "source" not in chunk:
            chunk.insert(3, "source", name)
        offset += len(chunk)
        text = pa.Table.from_pandas(chunk[["id", "clean_text"]], preserve_index=False)
        feats = pa.Table.from_pandas(chunk.drop(columns=["clean_text"]), preserve_index=False)
        if feat_writer is None:
            feat_writer = pq.ParquetWriter(f"data/{name}_features.parquet", feats.schema)
            text_writer = pq.ParquetWriter(f"data/{name}_text.parquet", text.schema)
        feat_writer.write_table(feats)
        text_writer.write_table(text)
    feat_writer.close()
    text_writer.close()
    print(f"{name}: {offset} rows", flush=True)


if __name__ == "__main__":
    for path in ["data/features.parquet", "data/text.parquet"]:
        if os.path.exists(path):
            os.remove(path)
    for name, src in DATASETS.items():
        convert(name, src)
