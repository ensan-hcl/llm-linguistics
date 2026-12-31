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


def test_startup_reconnect_still_requires_a_tool_free_completed_stream():
    retry = {
        "type": "error",
        "message": (
            "Reconnecting... 2/5 (unexpected status 403 Forbidden: Unknown error, "
            "url: wss://chatgpt.com/backend-api/codex/responses, cf-ray: a72834472f5ee36a-NRT)"
        ),
    }
    answer = {"type": "item.completed", "item": {"type": "agent_message", "text": '{"a":true}'}}
    fallback = {
        "type": "item.completed",
        "item": {"type": "error", "message": "Falling back from WebSockets to HTTPS transport."},
    }
    stream = events(retry, fallback, answer)
    assert parse_events(stream, allow_startup_reconnect=True) == ("test-thread", '{"a":true}')
    with pytest.raises(ValueError, match="Unexpected Codex event"):
        parse_events(stream)
    with pytest.raises(ValueError, match="completed, tool-free"):
        parse_events(events(retry), allow_startup_reconnect=True)
    tool = {"type": "item.started", "item": {"type": "mcp_tool_call"}}
    with pytest.raises(ValueError, match="Disallowed Codex event"):
        parse_events(events(retry, fallback, tool, answer), allow_startup_reconnect=True)
