"""Offline regression tests for execution-round accounting."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.executor import TaskExecutor
from llm.provider import LLMProvider


def plan(should_continue=True, tool_count=1):
    return {
        "should_continue": should_continue,
        "reasoning": "Scripted test plan",
        "planned_tools": [
            {"tool": "test:echo", "parameters": {"text": str(index)}}
            for index in range(tool_count)
        ],
    }


class ExecutionRoundsTests(unittest.IsolatedAsyncioTestCase):
    async def execute_plans(self, plans, max_rounds, *, tool_error=False):
        responses = [json.dumps(item) for item in plans] + ["Test solution"]
        create_completion = AsyncMock(side_effect=[
            SimpleNamespace(choices=[SimpleNamespace(
                message=SimpleNamespace(content=response)
            )])
            for response in responses
        ])
        client = SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=create_completion)
        ))
        llm = LLMProvider(client, "test-model", "openai")
        call_tool = AsyncMock(return_value=SimpleNamespace(
            isError=tool_error,
            content=[SimpleNamespace(text="Test tool result")],
        ))
        server_manager = SimpleNamespace(
            all_tools={"test:echo": {
                "server": "test",
                "description": "Echo a test value",
                "input_schema": {"type": "object"},
            }},
            call_tool=call_tool,
        )
        executor = TaskExecutor(llm, server_manager)

        with patch(
            "agent.executor.config_loader.get_max_execution_rounds",
            return_value=max_rounds,
        ):
            result = await executor.execute("Run the scripted test task")

        self.assertEqual(result["solution"], "Test solution")
        self.assertEqual(create_completion.await_count, len(plans) + 1)
        self.assertEqual(call_tool.await_count, len(result["execution_results"]))
        return result

    async def test_counts_the_only_round_when_budget_is_exhausted(self):
        result = await self.execute_plans([plan()], max_rounds=1)
        self.assertEqual([r["round_num"] for r in result["execution_results"]], [1])
        self.assertEqual(result["total_rounds"], 1)

    async def test_counts_both_rounds_when_budget_is_exhausted(self):
        result = await self.execute_plans([plan(), plan()], max_rounds=2)
        self.assertEqual([r["round_num"] for r in result["execution_results"]], [1, 2])
        self.assertEqual(result["total_rounds"], 2)

    async def test_stop_before_any_tools_reports_zero_rounds(self):
        result = await self.execute_plans([plan(False, 0)], max_rounds=2)
        self.assertEqual(result["execution_results"], [])
        self.assertEqual(result["total_rounds"], 0)

    async def test_stop_after_one_round_does_not_count_the_stop_decision(self):
        result = await self.execute_plans([plan(), plan(False, 0)], max_rounds=2)
        self.assertEqual([r["round_num"] for r in result["execution_results"]], [1])
        self.assertEqual(result["total_rounds"], 1)

    async def test_empty_initial_plan_reports_zero_rounds(self):
        result = await self.execute_plans([plan(tool_count=0)], max_rounds=2)
        self.assertEqual(result["execution_results"], [])
        self.assertEqual(result["total_rounds"], 0)

    async def test_empty_later_plan_does_not_add_a_round(self):
        result = await self.execute_plans([plan(), plan(tool_count=0)], max_rounds=2)
        self.assertEqual([r["round_num"] for r in result["execution_results"]], [1])
        self.assertEqual(result["total_rounds"], 1)

    async def test_multiple_tool_calls_in_one_round_count_as_one_round(self):
        result = await self.execute_plans([plan(tool_count=2)], max_rounds=1)
        self.assertEqual([r["round_num"] for r in result["execution_results"]], [1, 1])
        self.assertEqual(result["total_rounds"], 1)

    async def test_a_round_with_a_tool_error_still_counts(self):
        result = await self.execute_plans([plan()], max_rounds=1, tool_error=True)
        self.assertFalse(result["execution_results"][0]["success"])
        self.assertEqual(result["execution_results"][0]["round_num"], 1)
        self.assertEqual(result["total_rounds"], 1)

    async def test_zero_round_budget_synthesizes_without_executing_tools(self):
        result = await self.execute_plans([], max_rounds=0)
        self.assertEqual(result["execution_results"], [])
        self.assertEqual(result["total_rounds"], 0)


if __name__ == "__main__":
    unittest.main()
