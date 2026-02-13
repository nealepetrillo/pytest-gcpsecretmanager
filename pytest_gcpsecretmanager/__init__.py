"""pytest-gcpsecretmanager — a pytest plugin for mocking GCP Secret Manager."""

from pytest_gcpsecretmanager.exceptions import (
    AlreadyExists,
    DeadlineExceeded,
    FailedPrecondition,
    InvalidArgument,
    NotFound,
    PermissionDenied,
    ResourceExhausted,
)
from pytest_gcpsecretmanager.fake_async_client import (
    FakeSecretManagerServiceAsyncClient,
)
from pytest_gcpsecretmanager.fake_client import (
    FakeSecretManagerServiceClient,
    _FailureInjector,
)
from pytest_gcpsecretmanager.state import SecretStore
from pytest_gcpsecretmanager.types import (
    AccessSecretVersionResponse,
    Replication,
    Secret,
    SecretPayload,
    SecretVersion,
    SecretVersionState,
)

__all__ = [
    "AccessSecretVersionResponse",
    "AlreadyExists",
    "DeadlineExceeded",
    "FailedPrecondition",
    "FakeSecretManagerServiceAsyncClient",
    "FakeSecretManagerServiceClient",
    "InvalidArgument",
    "NotFound",
    "PermissionDenied",
    "Replication",
    "ResourceExhausted",
    "Secret",
    "SecretPayload",
    "SecretStore",
    "SecretVersion",
    "SecretVersionState",
    "_FailureInjector",
]
