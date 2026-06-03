from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Any

from database import write_agent_log

try:
    from fastapi import HTTPException
except Exception:
    HTTPException = None


@dataclass
class AgentResult:
    agent_name: str
    task: str
    execution_time_ms: int
    output_summary: str
    status: str = "success"


class BaseAgent:
    name = "Base Agent"
    task = "Run agent task"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        started = perf_counter()
        status = "success"
        try:
            next_state = self.execute(state)
            summary = self.summarize(next_state)
        except Exception as exc:
            if HTTPException is not None and isinstance(exc, HTTPException):
                elapsed_ms = int((perf_counter() - started) * 1000)
                write_agent_log(
                    user_id=state.get("user_id"),
                    article_id=state.get("article_id"),
                    agent_name=self.name,
                    task=self.task,
                    execution_time_ms=elapsed_ms,
                    output_summary=str(exc.detail)[:240],
                    status="failed",
                )
                raise
            status = "failed"
            next_state = {**state, "error": str(exc)}
            summary = str(exc)[:240]
        elapsed_ms = int((perf_counter() - started) * 1000)
        result = AgentResult(self.name, self.task, elapsed_ms, summary, status)
        next_state.setdefault("agent_results", []).append(result)
        write_agent_log(
            user_id=next_state.get("user_id"),
            article_id=next_state.get("article_id"),
            agent_name=result.agent_name,
            task=result.task,
            execution_time_ms=result.execution_time_ms,
            output_summary=result.output_summary,
            status=result.status,
        )
        if status == "failed":
            raise RuntimeError(summary)
        return next_state

    def execute(self, state: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    def summarize(self, state: dict[str, Any]) -> str:
        return "Task completed."
