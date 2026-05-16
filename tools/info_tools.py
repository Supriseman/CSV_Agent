from __future__ import annotations

from io import StringIO

import pandas as pd


def dataframe_info(df: pd.DataFrame) -> str:
    """Return the text output of df.info()."""
    buffer = StringIO()
    df.info(buf=buffer)
    return buffer.getvalue()


def dataframe_head(df: pd.DataFrame, rows: int = 5) -> str:
    """Return the first rows as markdown for LLM-friendly inspection."""
    return df.head(rows).to_markdown(index=False)


def dataframe_describe(df: pd.DataFrame) -> str:
    """Return descriptive statistics for all columns."""
    if df.empty:
        return "DataFrame is empty."
    return df.describe(include="all").transpose().to_markdown()


def missing_values_summary(df: pd.DataFrame) -> str:
    """Return missing-value counts and percentages per column."""
    total_rows = len(df)
    missing = df.isna().sum()
    summary = pd.DataFrame(
        {
            "missing_count": missing,
            "missing_percent": (missing / total_rows * 100 if total_rows else 0).round(2),
            "dtype": df.dtypes.astype(str),
        }
    )
    return summary.to_markdown()


def dataframe_schema(df: pd.DataFrame) -> dict[str, str]:
    """Return column names and pandas dtypes."""
    return {column: str(dtype) for column, dtype in df.dtypes.items()}

