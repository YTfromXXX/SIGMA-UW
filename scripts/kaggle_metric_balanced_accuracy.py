"""Balanced accuracy as a Kaggle-style custom metric (Name That Persona).

Interface (from memory of Kaggle's metric notebooks; CHECK it against Kaggle's current docs):
    score(solution, submission, row_id_column_name) -> float
Both arguments are pandas DataFrames. `solution` has the id column and `seat`; `submission` has the
id column and `seat`. The score is the mean, over the seats in the solution, of the share of that
seat's rows named correctly. Chance level for 18 seats: about 0.056.
"""
import pandas as pd

SEATS = [f"S{i}" for i in range(1, 11)] + [f"N{i}" for i in range(1, 9)]


class ParticipantVisibleError(Exception):
    """Messages of this kind may be shown to the participant."""


def score(solution: pd.DataFrame, submission: pd.DataFrame, row_id_column_name: str) -> float:
    for df in (solution, submission):
        if row_id_column_name not in df.columns or "seat" not in df.columns:
            raise ParticipantVisibleError(f"columns must be {row_id_column_name!r} and 'seat'")
    if submission[row_id_column_name].duplicated().any():
        raise ParticipantVisibleError("duplicate ids in the submission")
    if set(submission[row_id_column_name]) != set(solution[row_id_column_name]):
        raise ParticipantVisibleError("the submission must contain every test id once, and no other id")
    bad = sorted(set(submission["seat"]) - set(SEATS))
    if bad:
        raise ParticipantVisibleError(f"unknown seats: {bad[:3]}")
    merged = solution[[row_id_column_name, "seat"]].merge(
        submission[[row_id_column_name, "seat"]], on=row_id_column_name, suffixes=("_true", "_pred"))
    recall = (merged["seat_true"] == merged["seat_pred"]).groupby(merged["seat_true"]).mean()
    return float(recall.mean())
