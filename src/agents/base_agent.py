"""
Tests for BaseAgent.execute().
Run: python -m pytest tests/test_base_agent.py -v
"""
import pytest

from src.agents.base_agent import BaseAgent


class FailingAgent(BaseAgent):
    """Fails with the given error on every call and counts the calls."""

    def __init__(self, error):
        super().__init__(agent_name="FailingAgent", model="none", retry_delay=0)
        self.error = error
        self.calls = 0

    def run(self):
        self.calls += 1
        raise self.error


def test_bad_input_is_not_retried():
    agent = FailingAgent(ValueError("CV text cannot be empty."))
    with pytest.raises(ValueError):
        agent.execute()
    assert agent.calls == 1


def test_other_errors_are_retried():
    agent = FailingAgent(RuntimeError("temporary failure"))
    with pytest.raises(RuntimeError):
        agent.execute()
    assert agent.calls == 3
