"""Score English word tokens against the 2018 NRC VAD release."""
import csv
import re
import unicodedata
from itertools import chain


def tokenize(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    text = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", text)
    text = re.sub(r"https?://[^\s<>]+", " ", text)
    return re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", text)


def load_lexicon(path):
    lexicon = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file, delimiter="\t", quoting=csv.QUOTE_NONE)
        first = next(rows, None)
        if first is None:
            raise ValueError("Empty lexicon")
        header = [value.strip().lower() for value in first]
        includes_header = header == ["word", "valence", "arousal", "dominance"]
        entries = rows if includes_header else chain((first,), rows)
        for line, row in enumerate(entries, 2 if includes_header else 1):
            if len(row) != 4:
                raise ValueError(f"Invalid lexicon row {line}")
            word = unicodedata.normalize("NFKC", row[0]).strip().casefold().replace("’", "'")
            scores = tuple(float(value) for value in row[1:])
            if not word or word in lexicon or not all(0 <= value <= 1 for value in scores):
                raise ValueError(f"Invalid or duplicate lexicon entry on row {line}")
            lexicon[word] = scores[:2]
    if not lexicon:
        raise ValueError("Empty lexicon")
    return lexicon


def score(text, lexicon):
    tokens = tokenize(text)
    hits = [lexicon[token] for token in tokens if token in lexicon]
    matched = len(hits)
    return {
        "valence": sum(hit[0] for hit in hits) / matched if matched else None,
        "arousal": sum(hit[1] for hit in hits) / matched if matched else None,
        "tokens": len(tokens), "matched_tokens": matched,
        "coverage": matched / len(tokens) if tokens else None,
    }
