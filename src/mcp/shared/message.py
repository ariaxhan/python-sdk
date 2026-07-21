"""Message wrapper with metadata support.

This module defines a wrapper type that combines JSONRPCMessage with metadata
to support transport-specific features like resumability.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from mcp_types import JSONRPCMessage, RequestId

ResumptionToken = str

ResumptionTokenUpdateCallback = Callable[[ResumptionToken], Awaitable[None]]

# Callback type for closing SSE streams without terminating
CloseSSEStreamCallback = Callable[[], Awaitable[None]]


@dataclass
class ClientMessageMetadata:
    """Metadata specific to client messages."""

    resumption_token: ResumptionToken | None = None
    on_resumption_token_update: Callable[[ResumptionToken], Awaitable[None]] | None = None
    # Per-message HTTP headers (e.g. MCP-Protocol-Version, Mcp-Method) the transport should set.
    headers: dict[str, str] | None = None


@dataclass
class ServerMessageMetadata:
    """Metadata specific to server messages."""

    related_request_id: RequestId | None = None
    # Transport-specific request context (e.g. starlette Request for HTTP
    # transports, None for stdio). Typed as Any because the server layer is
    # transport-agnostic.
    request_context: Any = None
    # Callback to close SSE stream for the current request without terminating
    close_sse_stream: CloseSSEStreamCallback | None = None
    # Callback to close the standalone GET SSE stream (for unsolicited notifications)
    close_standalone_sse_stream: CloseSSEStreamCallback | None = None
    # Opaque per-connection token an inbound transport (e.g. streamable HTTP) can
    # stamp on a *request* message, identifying the specific physical stream a
    # response must return on. Unlike the JSON-RPC `id` on the message itself,
    # this is minted by the transport and never derived from anything the peer
    # sent, so it stays unique even when two concurrent requests share an id
    # (legal per JSON-RPC - ids are only unique within one client's own stream).
    # `mcp.shared.jsonrpc_dispatcher` reads this off the inbound request's
    # metadata and stamps it as `related_request_id` on every outbound message
    # tied to that request - both server-initiated notifications and, unlike
    # today, the terminal response - so a transport that set `stream_id` can
    # route all of them back to the right stream instead of the bare id. Only
    # meaningful on an inbound `SessionMessage`; outbound messages carry the
    # routing value via `related_request_id` instead.
    stream_id: str | None = None


MessageMetadata = ClientMessageMetadata | ServerMessageMetadata | None


@dataclass
class SessionMessage:
    """A message with specific metadata for transport-specific features."""

    message: JSONRPCMessage
    metadata: MessageMetadata = None
