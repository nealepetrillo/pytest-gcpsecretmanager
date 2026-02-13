"""Exception types matching ``google.api_core.exceptions``.

If the real library is installed, re-exports its classes.  Otherwise provides
lightweight stand-ins with the same constructor signature.
"""

from __future__ import annotations

try:
    from google.api_core.exceptions import (  # type: ignore[import-not-found]
        AlreadyExists,
        DeadlineExceeded,
        FailedPrecondition,
        InvalidArgument,
        NotFound,
        PermissionDenied,
        ResourceExhausted,
    )
except ImportError:  # pragma: no cover – only when google libs absent

    class _GrpcError(Exception):
        """Minimal stand-in for ``google.api_core.exceptions.GoogleAPICallError``."""

        def __init__(self, message: str = "") -> None:
            super().__init__(message)
            self.message = message

    class NotFound(_GrpcError):  # type: ignore[no-redef]
        code = 404

    class AlreadyExists(_GrpcError):  # type: ignore[no-redef]
        code = 409

    class PermissionDenied(_GrpcError):  # type: ignore[no-redef]
        code = 403

    class FailedPrecondition(_GrpcError):  # type: ignore[no-redef]
        code = 400

    class InvalidArgument(_GrpcError):  # type: ignore[no-redef]
        code = 400

    class ResourceExhausted(_GrpcError):  # type: ignore[no-redef]
        code = 429

    class DeadlineExceeded(_GrpcError):  # type: ignore[no-redef]
        code = 504


__all__ = [
    "AlreadyExists",
    "DeadlineExceeded",
    "FailedPrecondition",
    "InvalidArgument",
    "NotFound",
    "PermissionDenied",
    "ResourceExhausted",
]
