"""Patching mechanism to intercept GCP Secret Manager client imports."""

from __future__ import annotations

import sys
import types
from typing import Any
from unittest import mock

from pytest_gcpsecretmanager.fake_async_client import (
    FakeSecretManagerServiceAsyncClient,
)
from pytest_gcpsecretmanager.fake_client import FakeSecretManagerServiceClient

_SYNC_TARGETS = [
    "google.cloud.secretmanager.SecretManagerServiceClient",
    "google.cloud.secretmanager_v1.SecretManagerServiceClient",
    "google.cloud.secretmanager_v1.services.secret_manager_service.SecretManagerServiceClient",
]

_ASYNC_TARGETS = [
    "google.cloud.secretmanager.SecretManagerServiceAsyncClient",
    "google.cloud.secretmanager_v1.SecretManagerServiceAsyncClient",
    "google.cloud.secretmanager_v1.services.secret_manager_service.SecretManagerServiceAsyncClient",
]


class SecretManagerPatcher:
    """Manages ``mock.patch`` and ``sys.modules`` interception."""

    def __init__(self) -> None:
        self._patches: list[mock._patch[Any]] = []
        self._injected_modules: list[str] = []

    def start(self) -> None:
        self._patch_existing_targets()
        self._inject_fake_modules()

    def stop(self) -> None:
        for p in self._patches:
            p.stop()
        self._patches.clear()

        for mod_name in self._injected_modules:
            sys.modules.pop(mod_name, None)
        self._injected_modules.clear()

    def _patch_existing_targets(self) -> None:
        for target in _SYNC_TARGETS:
            self._try_patch(target, FakeSecretManagerServiceClient)
        for target in _ASYNC_TARGETS:
            self._try_patch(target, FakeSecretManagerServiceAsyncClient)

    def _try_patch(self, target: str, replacement: type) -> None:
        """Attempt to patch *target*; silently skip if not importable."""
        try:
            p = mock.patch(target, replacement)
            p.start()
            self._patches.append(p)
        except (ModuleNotFoundError, AttributeError):
            pass

    def _inject_fake_modules(self) -> None:
        """If the real SDK is not installed, inject fake modules so that
        ``from google.cloud.secretmanager import SecretManagerServiceClient``
        works in test code.
        """
        if "google.cloud.secretmanager" in sys.modules:
            return

        # Build module hierarchy
        modules_to_inject: dict[str, types.ModuleType] = {}

        for name in (
            "google",
            "google.cloud",
            "google.cloud.secretmanager",
            "google.cloud.secretmanager_v1",
        ):
            if name not in sys.modules:
                mod = types.ModuleType(name)
                mod.__package__ = name
                mod.__path__ = []
                modules_to_inject[name] = mod

        # Set client attributes on the secretmanager modules
        for suffix in ("google.cloud.secretmanager", "google.cloud.secretmanager_v1"):
            sm_mod: types.ModuleType | None = modules_to_inject.get(
                suffix
            ) or sys.modules.get(suffix)
            if sm_mod is not None:
                sm_mod.SecretManagerServiceClient = FakeSecretManagerServiceClient  # type: ignore[attr-defined]
                sm_mod.SecretManagerServiceAsyncClient = (  # type: ignore[attr-defined]
                    FakeSecretManagerServiceAsyncClient
                )

        # Install into sys.modules
        for name, mod in modules_to_inject.items():
            sys.modules[name] = mod
            self._injected_modules.append(name)

        # Wire up parent → child references
        google = sys.modules.get("google")
        cloud = sys.modules.get("google.cloud")
        sm = sys.modules.get("google.cloud.secretmanager")
        sm_v1 = sys.modules.get("google.cloud.secretmanager_v1")
        if google and cloud:
            google.cloud = cloud  # type: ignore[attr-defined]
        if cloud and sm:
            cloud.secretmanager = sm  # type: ignore[attr-defined]
        if cloud and sm_v1:
            cloud.secretmanager_v1 = sm_v1  # type: ignore[attr-defined]
