from __future__ import annotations

import ast
import contextlib
from dataclasses import dataclass
from io import StringIO
from typing import Any

import numpy as np
import pandas as pd

from tools.cleaning_tools import (
    CleaningReport,
    drop_duplicates,
    drop_rows_with_missing,
    fill_missing_with_mean,
    fill_missing_with_median,
    fill_missing_with_mode,
    fill_missing_with_value,
)


DISALLOWED_NAMES = {
    "__import__",
    "compile",
    "eval",
    "exec",
    "globals",
    "locals",
    "open",
    "input",
}

DISALLOWED_MODULES = {
    "os",
    "pathlib",
    "shutil",
    "subprocess",
    "sys",
    "socket",
    "requests",
    "urllib",
}

DISALLOWED_ATTRIBUTES = {
    "read_csv",
    "read_excel",
    "read_json",
    "to_csv",
    "to_excel",
    "to_json",
    "to_pickle",
}


@dataclass
class ExecutionResult:
    success: bool
    stdout: str
    error: str | None
    code: str


class PythonRepl:
    """Small Pandas execution environment for agent-generated cleaning code."""

    def __init__(self, df: pd.DataFrame) -> None:
        self.df = df
        self.report = CleaningReport()

    def run(self, code: str) -> ExecutionResult:
        try:
            self._validate_ast(code)
            stdout = StringIO()
            env = self._build_env()
            with contextlib.redirect_stdout(stdout):
                exec(compile(code, "<csv-agent>", "exec"), env, env)
            candidate_df = env.get("df")
            if not isinstance(candidate_df, pd.DataFrame):
                raise TypeError("The code must leave a pandas DataFrame named 'df'.")
            self.df = candidate_df
            return ExecutionResult(True, stdout.getvalue(), None, code)
        except Exception as exc:
            return ExecutionResult(False, "", f"{type(exc).__name__}: {exc}", code)

    def _build_env(self) -> dict[str, Any]:
        return {
            "__builtins__": {
                "abs": abs,
                "all": all,
                "any": any,
                "bool": bool,
                "dict": dict,
                "enumerate": enumerate,
                "float": float,
                "int": int,
                "len": len,
                "list": list,
                "max": max,
                "min": min,
                "print": print,
                "range": range,
                "round": round,
                "set": set,
                "str": str,
                "sum": sum,
                "tuple": tuple,
            },
            "df": self.df.copy(),
            "np": np,
            "pd": pd,
            "report": self.report,
            "drop_duplicates": drop_duplicates,
            "drop_rows_with_missing": drop_rows_with_missing,
            "fill_missing_with_value": fill_missing_with_value,
            "fill_missing_with_mean": fill_missing_with_mean,
            "fill_missing_with_median": fill_missing_with_median,
            "fill_missing_with_mode": fill_missing_with_mode,
        }

    @staticmethod
    def _validate_ast(code: str) -> None:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                modules = []
                if isinstance(node, ast.Import):
                    modules = [alias.name.split(".")[0] for alias in node.names]
                elif node.module:
                    modules = [node.module.split(".")[0]]
                blocked = sorted(set(modules) & DISALLOWED_MODULES)
                if blocked:
                    raise ValueError(f"Importing {', '.join(blocked)} is not allowed.")
            if isinstance(node, ast.Name) and node.id in DISALLOWED_NAMES:
                raise ValueError(f"Using '{node.id}' is not allowed.")
            if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
                raise ValueError("Dunder attribute access is not allowed.")
            if isinstance(node, ast.Attribute) and node.attr in DISALLOWED_ATTRIBUTES:
                raise ValueError(f"Calling '{node.attr}' is not allowed inside the REPL.")
