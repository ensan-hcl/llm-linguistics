import json

import pytest

from llm_linguistics.codex import parse_events


def events(*items):
    return "\n".join(
        json.dumps(event)
        for event in (
            {"type": "thread.started", "thread_id": "test-thread"},
            {"type": "turn.started"},
            *items,
            {"type": "turn.completed"},
        )
    )


def test_codex_tool_free_response():
    raw = '{"i":true}'
    assert parse_events(
        events({"type": "item.completed", "item": {"type": "agent_message", "text": raw}})
    ) == ("test-thread", raw)


@pytest.mark.parametrize(
    "kind", ["command_execution", "web_search", "mcp_tool_call", "file_change"]
)
def test_codex_tool_use_invalidates_observation(kind):
    with pytest.raises(ValueError, match="Disallowed"):
        parse_events(events({"type": "item.started", "item": {"type": kind}}))
