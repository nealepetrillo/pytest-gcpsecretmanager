"""Resource name parsing for GCP Secret Manager paths."""

from __future__ import annotations

import re
from dataclasses import dataclass


_SECRET_RE = re.compile(r"^projects/(?P<project>[^/]+)/secrets/(?P<secret_id>[^/]+)$")
_VERSION_RE = re.compile(
    r"^projects/(?P<project>[^/]+)/secrets/(?P<secret_id>[^/]+)"
    r"/versions/(?P<version>[^/]+)$"
)


@dataclass(frozen=True)
class ParsedSecretName:
    project: str
    secret_id: str

    @property
    def name(self) -> str:
        return f"projects/{self.project}/secrets/{self.secret_id}"


@dataclass(frozen=True)
class ParsedVersionName:
    project: str
    secret_id: str
    version: str

    @property
    def secret_name(self) -> str:
        return f"projects/{self.project}/secrets/{self.secret_id}"

    @property
    def name(self) -> str:
        return (
            f"projects/{self.project}/secrets/{self.secret_id}/versions/{self.version}"
        )


def parse_secret_name(name: str) -> ParsedSecretName:
    """Parse ``projects/{p}/secrets/{s}`` into a ``ParsedSecretName``."""
    m = _SECRET_RE.match(name)
    if not m:
        raise ValueError(f"Invalid secret name: {name!r}")
    return ParsedSecretName(project=m["project"], secret_id=m["secret_id"])


def parse_version_name(name: str) -> ParsedVersionName:
    """Parse ``projects/{p}/secrets/{s}/versions/{v}`` into a ``ParsedVersionName``."""
    m = _VERSION_RE.match(name)
    if not m:
        raise ValueError(f"Invalid secret version name: {name!r}")
    return ParsedVersionName(
        project=m["project"],
        secret_id=m["secret_id"],
        version=m["version"],
    )
