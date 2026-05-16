from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class CleaningReport:
    actions: list[str] = field(default_factory=list)

    def add(self, message: str) -> None:
        self.actions.append(message)

    def as_text(self) -> str:
        return "\n".join(f"- {action}" for action in self.actions) or "- No cleaning action recorded."


def drop_duplicates(df: pd.DataFrame, report: CleaningReport | None = None) -> pd.DataFrame:
    before = len(df)
    cleaned = df.drop_duplicates()
    removed = before - len(cleaned)
    if report is not None:
        report.add(f"Removed {removed} duplicate row(s).")
    return cleaned


def drop_rows_with_missing(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    report: CleaningReport | None = None,
) -> pd.DataFrame:
    before = len(df)
    cleaned = df.dropna(subset=columns)
    removed = before - len(cleaned)
    target = ", ".join(columns) if columns else "any column"
    if report is not None:
        report.add(f"Removed {removed} row(s) with missing values in {target}.")
    return cleaned


def fill_missing_with_value(
    df: pd.DataFrame,
    column: str,
    value: object,
    report: CleaningReport | None = None,
) -> pd.DataFrame:
    cleaned = df.copy()
    before = int(cleaned[column].isna().sum())
    cleaned[column] = cleaned[column].fillna(value)
    if report is not None:
        report.add(f"Filled {before} missing value(s) in '{column}' with {value!r}.")
    return cleaned


def fill_missing_with_mean(
    df: pd.DataFrame,
    column: str,
    report: CleaningReport | None = None,
) -> pd.DataFrame:
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise TypeError(f"Column '{column}' is not numeric, so mean imputation is not valid.")
    mean_value = df[column].mean()
    return fill_missing_with_value(df, column, mean_value, report)


def fill_missing_with_median(
    df: pd.DataFrame,
    column: str,
    report: CleaningReport | None = None,
) -> pd.DataFrame:
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise TypeError(f"Column '{column}' is not numeric, so median imputation is not valid.")
    median_value = df[column].median()
    return fill_missing_with_value(df, column, median_value, report)


def fill_missing_with_mode(
    df: pd.DataFrame,
    column: str,
    report: CleaningReport | None = None,
) -> pd.DataFrame:
    mode_values = df[column].mode(dropna=True)
    if mode_values.empty:
        raise ValueError(f"Column '{column}' has no non-null value to use as mode.")
    return fill_missing_with_value(df, column, mode_values.iloc[0], report)

