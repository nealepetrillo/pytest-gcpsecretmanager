"""End-to-end tests using pytester to verify plugin auto-discovery and fixtures."""

import pytest

pytest_plugins = ["pytester"]


@pytest.fixture()
def pytester_with_plugin(pytester):
    """A pytester instance with our plugin's package on sys.path."""
    pytester.syspathinsert()
    return pytester


class TestPluginAutoloads:
    def test_fixtures_available(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            def test_secret_manager_fixture(secret_manager):
                assert secret_manager is not None

            def test_client_fixture(secret_manager_client):
                assert secret_manager_client is not None

            def test_injector_fixture(secret_failure_injector):
                assert secret_failure_injector is not None
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=3)

    def test_async_client_fixture(self, pytester_with_plugin):
        pytester_with_plugin.makeini(
            "[pytest]\nasyncio_mode = auto\n"
        )
        pytester_with_plugin.makepyfile(
            """
            import pytest

            async def test_async_client(secret_manager_async_client):
                assert secret_manager_async_client is not None
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)


class TestMarkers:
    def test_secret_marker(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            import pytest

            @pytest.mark.secret("my-secret", "my-value")
            def test_marker(secret_manager):
                resp = secret_manager.access_secret_version(
                    "test-project", "my-secret", "latest"
                )
                assert resp.payload.data == b"my-value"
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)

    def test_secret_marker_with_list(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            import pytest

            @pytest.mark.secret("s", ["v1", "v2", "v3"])
            def test_versions(secret_manager):
                resp = secret_manager.access_secret_version(
                    "test-project", "s", "latest"
                )
                assert resp.payload.data == b"v3"

                resp = secret_manager.access_secret_version(
                    "test-project", "s", "1"
                )
                assert resp.payload.data == b"v1"
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)

    def test_secret_failure_marker_permanent(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            import pytest
            from pytest_gcpsecretmanager.exceptions import PermissionDenied

            @pytest.mark.secret_failure(
                "access_secret_version", PermissionDenied("denied")
            )
            def test_perm_denied(secret_manager, secret_manager_client):
                with pytest.raises(PermissionDenied):
                    secret_manager_client.access_secret_version(
                        name="projects/p/secrets/s/versions/1"
                    )
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)

    def test_secret_failure_marker_transient(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            import pytest
            from pytest_gcpsecretmanager.exceptions import DeadlineExceeded

            @pytest.mark.secret("s", "value")
            @pytest.mark.secret_failure(
                "access_secret_version",
                DeadlineExceeded("timeout"),
                transient=True,
                count=1,
            )
            def test_transient(secret_manager, secret_manager_client):
                with pytest.raises(DeadlineExceeded):
                    secret_manager_client.access_secret_version(
                        name="projects/test-project/secrets/s/versions/latest"
                    )
                # Should succeed now
                resp = secret_manager_client.access_secret_version(
                    name="projects/test-project/secrets/s/versions/latest"
                )
                assert resp.payload.data == b"value"
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)


class TestPatching:
    def test_sync_import_patched(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            def test_import_patched(secret_manager):
                from google.cloud.secretmanager import SecretManagerServiceClient
                from pytest_gcpsecretmanager.fake_client import (
                    FakeSecretManagerServiceClient,
                )
                client = SecretManagerServiceClient()
                assert isinstance(client, FakeSecretManagerServiceClient)
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)

    def test_async_import_patched(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            def test_import_patched(secret_manager):
                from google.cloud.secretmanager import (
                    SecretManagerServiceAsyncClient,
                )
                from pytest_gcpsecretmanager.fake_async_client import (
                    FakeSecretManagerServiceAsyncClient,
                )
                client = SecretManagerServiceAsyncClient()
                assert isinstance(client, FakeSecretManagerServiceAsyncClient)
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)

    def test_v1_import_patched(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            def test_v1_import(secret_manager):
                from google.cloud.secretmanager_v1 import (
                    SecretManagerServiceClient,
                )
                from pytest_gcpsecretmanager.fake_client import (
                    FakeSecretManagerServiceClient,
                )
                client = SecretManagerServiceClient()
                assert isinstance(client, FakeSecretManagerServiceClient)
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=1)


class TestIsolation:
    def test_state_isolated_between_tests(self, pytester_with_plugin):
        pytester_with_plugin.makepyfile(
            """
            import pytest
            from pytest_gcpsecretmanager.exceptions import NotFound

            def test_first(secret_manager):
                secret_manager.set_secret("ephemeral", "only-here")

            def test_second(secret_manager):
                with pytest.raises(NotFound):
                    secret_manager.access_secret_version(
                        "test-project", "ephemeral", "latest"
                    )
            """
        )
        result = pytester_with_plugin.runpytest()
        result.assert_outcomes(passed=2)
