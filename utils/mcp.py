"""The message envelope the agents use to talk to each other (in-process).

This is the project's own lightweight protocol, not the Model Context Protocol
wire format. For the official MCP interface, see mcp_server.py.
"""

import uuid

REQUIRED_FIELDS = {"sender", "receiver", "type", "trace_id", "payload"}


def create_mcp_message(sender, receiver, type_, payload=None, trace_id=None) -> dict:
    return {
        "sender": sender,
        "receiver": receiver,
        "type": type_,
        "trace_id": trace_id or str(uuid.uuid4()),
        "payload": payload or {},
    }


def validate_mcp_message(message: dict) -> None:
    missing = REQUIRED_FIELDS.difference(message)
    if missing:
        raise ValueError(f"Invalid agent message; missing: {', '.join(sorted(missing))}")
    if not isinstance(message["payload"], dict):
        raise ValueError("Agent message payload must be a dictionary")
