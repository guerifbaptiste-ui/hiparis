"""Validate the manual collection grid and acquisition metadata."""
import csv
from datetime import datetime, timedelta

import pandas as pd

from .benchmark import FIELDS, KEY, METADATA, design


def validate(path, allow_partial=False):
    expected = {tuple(row.values()) for row in design()}
    keys, sessions, rows, errors = set(), set(), [], []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"Expected CSV columns in this order: {', '.join(FIELDS)}")
        for row in reader:
            line = reader.line_num
            if None in row or any(value is None for value in row.values()):
                errors.append(f"Line {line}: wrong number of columns")
                continue
            key = tuple(row[field].strip() for field in KEY)
            if key not in expected or key in keys:
                errors.append(f"Line {line}: unknown or duplicate design key {key}")
                continue
            keys.add(key)
            text = row["response_text"]
            metadata = {field: row[field].strip() for field in METADATA}
            if not text.strip() and not any(metadata.values()):
                continue
            if not text.strip() or not all(metadata.values()):
                errors.append(f"Line {line}: response and all acquisition fields are required")
                continue
            try:
                timestamp = datetime.fromisoformat(metadata["collected_at_utc"].replace("Z", "+00:00"))
                if "T" not in metadata["collected_at_utc"] or timestamp.utcoffset() != timedelta(0):
                    raise ValueError
            except ValueError:
                errors.append(f"Line {line}: collected_at_utc must be an ISO 8601 timestamp in UTC")
            session = metadata["session_id"]
            if session in sessions:
                errors.append(f"Line {line}: session_id must be unique across responses")
            sessions.add(session)
            rows.append({**dict(zip(KEY, key)), **metadata, "response_text": text})
    if not allow_partial and len(rows) != len(expected):
        errors.append(f"Expected {len(expected)} recorded responses, found {len(rows)}")
    if errors:
        raise ValueError("\n".join(errors))
    return pd.DataFrame(rows, columns=FIELDS).sort_values(list(KEY)).reset_index(drop=True)
