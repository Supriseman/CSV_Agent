from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv

from agent.llm_clients import LLMClient, build_llm_client
from agent.prompts import REPAIR_PROMPT, SYSTEM_PROMPT
from tools.info_tools import (
    dataframe_describe,
    dataframe_head,
    dataframe_info,
    dataframe_schema,
    missing_values_summary,
)
from tools.python_repl import ExecutionResult, PythonRepl


@dataclass
class AgentResult:
    success: bool
    output_path: Path | None
    message: str
    plan: list[str] = field(default_factory=list)
    explanation: str = ""
    observations: list[str] = field(default_factory=list)
    execution_history: list[ExecutionResult] = field(default_factory=list)
    final_shape: tuple[int, int] | None = None


class CSVAgent:
    def __init__(
        self,
        model: str | None = None,
        max_retries: int = 3,
        provider: str | None = None,
        llm_client: LLMClient | None = None,
    ) -> None:
        load_dotenv()
        self.provider = (provider or os.getenv("LLM_PROVIDER", "gemini")).lower().strip()
        self.model = model or self._default_model_for_provider(self.provider)
        self.client = llm_client or build_llm_client(self.provider, self.model)
        self.max_retries = max_retries

    def run(self, csv_path: str | Path, user_request: str, output_path: str | Path) -> AgentResult:
        csv_path = Path(csv_path)
        output_path = Path(output_path)
        df = pd.read_csv(csv_path)
        observations = self._observe_dataframe(df)
        repl = PythonRepl(df)

        messages: list[dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": self._build_user_message(user_request, observations, df),
            },
        ]

        latest_plan: list[str] = []
        latest_explanation = ""
        execution_history: list[ExecutionResult] = []

        for attempt in range(1, self.max_retries + 1):
            decision = self._ask_llm(messages)
            latest_plan = self._coerce_string_list(decision.get("plan", []))
            latest_explanation = str(decision.get("explanation", "")).strip()
            code = self._sanitize_code(str(decision.get("code", "")).strip())

            if not code:
                result = ExecutionResult(False, "", "ValueError: LLM did not provide code.", "")
            else:
                result = repl.run(code)
            execution_history.append(result)

            if result.success:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                repl.df.to_csv(output_path, index=False)
                return AgentResult(
                    success=True,
                    output_path=output_path,
                    message="CSV cleaned successfully.",
                    plan=latest_plan,
                    explanation=latest_explanation,
                    observations=observations,
                    execution_history=execution_history,
                    final_shape=repl.df.shape,
                )

            messages.extend(
                [
                    {"role": "assistant", "content": json.dumps(decision, ensure_ascii=False)},
                    {
                        "role": "user",
                        "content": (
                            f"{REPAIR_PROMPT}\n\n"
                            f"Attempt: {attempt}/{self.max_retries}\n"
                            f"Error: {result.error}\n"
                            f"Failed code:\n```python\n{code}\n```\n\n"
                            f"Current observations:\n{self._format_observations(self._observe_dataframe(repl.df))}"
                        ),
                    },
                ]
            )

        return AgentResult(
            success=False,
            output_path=None,
            message="Agent could not produce executable cleaning code.",
            plan=latest_plan,
            explanation=latest_explanation,
            observations=observations,
            execution_history=execution_history,
            final_shape=repl.df.shape,
        )

    def _ask_llm(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        return self.client.complete_json(messages)

    def _observe_dataframe(self, df: pd.DataFrame) -> list[str]:
        return [
            "df.info():\n" + dataframe_info(df),
            "df.head():\n" + dataframe_head(df),
            "missing values:\n" + missing_values_summary(df),
            "df.describe(include='all'):\n" + dataframe_describe(df),
        ]

    def _build_user_message(self, user_request: str, observations: list[str], df: pd.DataFrame) -> str:
        schema = json.dumps(dataframe_schema(df), ensure_ascii=False, indent=2)
        return (
            f"Yeu cau nguoi dung:\n{user_request}\n\n"
            f"Schema columns/dtypes:\n{schema}\n\n"
            f"Quan sat bat buoc truoc khi chinh sua:\n{self._format_observations(observations)}"
        )

    @staticmethod
    def _format_observations(observations: list[str]) -> str:
        return "\n\n".join(f"---\n{item}" for item in observations)

    @staticmethod
    def _coerce_string_list(value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(item) for item in value]
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return []

    @staticmethod
    def _sanitize_code(code: str) -> str:
        fenced = re.fullmatch(r"```(?:python)?\s*(.*?)\s*```", code, flags=re.DOTALL | re.IGNORECASE)
        return fenced.group(1).strip() if fenced else code

    @staticmethod
    def _default_model_for_provider(provider: str) -> str:
        if provider == "gemini":
            return os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        if provider == "openai":
            return os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        raise ValueError("LLM_PROVIDER must be either 'openai' or 'gemini'.")

