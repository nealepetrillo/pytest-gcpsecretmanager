# Google Cloud Secret Manager Python Client (v2.26.0)

Package: `google-cloud-secret-manager`
Install: `pip install google-cloud-secret-manager`
Import: `from google.cloud import secretmanager` or `from google.cloud.secretmanager_v1 import types`

---

## SecretManagerServiceClient (Sync)

```python
from google.cloud import secretmanager

client = secretmanager.SecretManagerServiceClient(
    credentials=None,          # google.auth.credentials.Credentials
    transport=None,            # str | SecretManagerServiceTransport | Callable
    client_options=None,       # ClientOptions | dict
    client_info=DEFAULT,       # ClientInfo
)
```

### Factory Methods

```python
client = SecretManagerServiceClient.from_service_account_file("service-account.json")
client = SecretManagerServiceClient.from_service_account_info({"type": "service_account", ...})
```

### Properties

- `api_endpoint` → str
- `transport` → SecretManagerServiceTransport
- `universe_domain` → str

### Resource Path Helpers

```python
# Build paths
SecretManagerServiceClient.secret_path(project, secret)
# → "projects/{project}/secrets/{secret}"

SecretManagerServiceClient.secret_version_path(project, secret, version)
# → "projects/{project}/secrets/{secret}/versions/{version}"

SecretManagerServiceClient.common_project_path(project)
# → "projects/{project}"

SecretManagerServiceClient.common_location_path(project, location)
# → "projects/{project}/locations/{location}"

# Parse paths
SecretManagerServiceClient.parse_secret_path(path) → dict
SecretManagerServiceClient.parse_secret_version_path(path) → dict
SecretManagerServiceClient.parse_common_project_path(path) → dict
SecretManagerServiceClient.parse_common_location_path(path) → dict
```

---

## Core Methods

All methods accept either a typed Request object or a dict, plus keyword convenience args.
Common optional params on every method: `retry`, `timeout`, `metadata`.

### create_secret

```python
client.create_secret(
    request: CreateSecretRequest | dict = None,
    *,
    parent: str = None,          # "projects/{project}" or "projects/{project}/locations/{location}"
    secret_id: str = None,       # unique within project, max 255 chars, [a-zA-Z0-9_-]
    secret: Secret = None,       # Secret with initial field values (replication required)
) → Secret
```

**Example:**
```python
secret = client.create_secret(
    parent="projects/my-project",
    secret_id="my-secret",
    secret={"replication": {"automatic": {}}},
)
```

### add_secret_version

```python
client.add_secret_version(
    request: AddSecretVersionRequest | dict = None,
    *,
    parent: str = None,          # "projects/{project}/secrets/{secret}"
    payload: SecretPayload = None,
) → SecretVersion
```

**Example:**
```python
version = client.add_secret_version(
    parent="projects/my-project/secrets/my-secret",
    payload={"data": b"my-secret-value"},
)
```

### access_secret_version

```python
client.access_secret_version(
    request: AccessSecretVersionRequest | dict = None,
    *,
    name: str = None,  # "projects/*/secrets/*/versions/*" — supports "latest" alias
) → AccessSecretVersionResponse
```

**Response fields:**
- `response.name` → str (resource name)
- `response.payload` → SecretPayload
- `response.payload.data` → bytes (the secret data, max 64KiB)
- `response.payload.data_crc32c` → int (optional CRC32C checksum)

**Example:**
```python
response = client.access_secret_version(
    name="projects/my-project/secrets/my-secret/versions/latest"
)
secret_value = response.payload.data.decode("UTF-8")
```

### get_secret

```python
client.get_secret(
    request: GetSecretRequest | dict = None,
    *,
    name: str = None,  # "projects/*/secrets/*"
) → Secret
```

### get_secret_version

```python
client.get_secret_version(
    request: GetSecretVersionRequest | dict = None,
    *,
    name: str = None,  # "projects/*/secrets/*/versions/*" — supports "latest"
) → SecretVersion
```

### update_secret

```python
client.update_secret(
    request: UpdateSecretRequest | dict = None,
    *,
    secret: Secret = None,
    update_mask: FieldMask = None,
) → Secret
```

### delete_secret

```python
client.delete_secret(
    request: DeleteSecretRequest | dict = None,
    *,
    name: str = None,  # "projects/*/secrets/*"
) → None
```

### list_secrets

```python
client.list_secrets(
    request: ListSecretsRequest | dict = None,
    *,
    parent: str = None,  # "projects/{project}" or "projects/{project}/locations/{location}"
) → ListSecretsPager   # iterable of Secret
```

**Request fields:**
- `parent` (str, required)
- `page_size` (int, optional, max 25000)
- `page_token` (str, optional)
- `filter` (str, optional)

### list_secret_versions

```python
client.list_secret_versions(
    request: ListSecretVersionsRequest | dict = None,
    *,
    parent: str = None,  # "projects/*/secrets/*"
) → ListSecretVersionsPager  # iterable of SecretVersion
```

### destroy_secret_version

```python
client.destroy_secret_version(
    request: DestroySecretVersionRequest | dict = None,
    *,
    name: str = None,
) → SecretVersion   # state set to DESTROYED, data irrevocably deleted
```

### disable_secret_version

```python
client.disable_secret_version(
    request: DisableSecretVersionRequest | dict = None,
    *,
    name: str = None,
) → SecretVersion   # state set to DISABLED
```

### enable_secret_version

```python
client.enable_secret_version(
    request: EnableSecretVersionRequest | dict = None,
    *,
    name: str = None,
) → SecretVersion   # state set to ENABLED
```

### IAM Methods

```python
client.get_iam_policy(request: GetIamPolicyRequest | dict) → Policy
client.set_iam_policy(request: SetIamPolicyRequest | dict) → Policy
client.test_iam_permissions(request: TestIamPermissionsRequest | dict) → TestIamPermissionsResponse
```

### Location Methods

```python
client.get_location(request: GetLocationRequest) → Location
client.list_locations(request: ListLocationsRequest) → ListLocationsResponse
```

---

## SecretManagerServiceAsyncClient

Identical API to the sync client, but all methods are `async`. Default transport: `grpc_asyncio`.

```python
from google.cloud.secretmanager_v1 import SecretManagerServiceAsyncClient

client = SecretManagerServiceAsyncClient()
response = await client.access_secret_version(name="projects/my-project/secrets/my-secret/versions/latest")
```

---

## Types Reference

### Secret

```python
from google.cloud.secretmanager_v1.types import Secret

Secret(
    name: str,                              # output only — "projects/*/secrets/*"
    replication: Replication,               # required, immutable
    create_time: Timestamp,                 # output only
    labels: MutableMapping[str, str],       # max 64 labels, keys/values 1-63 chars
    topics: MutableSequence[Topic],         # up to 10 Pub/Sub topics for notifications
    expire_time: Timestamp,                 # oneof expiration — UTC expiry
    ttl: Duration,                          # oneof expiration — input only
    etag: str,                              # optimistic concurrency control
    rotation: Rotation,                     # rotation scheduling
    version_aliases: MutableMapping[str, int],  # alias→version number, max 50
    annotations: MutableMapping[str, str],  # custom metadata, total < 16KiB
    version_destroy_ttl: Duration,          # delayed destruction TTL
    customer_managed_encryption: CustomerManagedEncryption,
    tags: MutableMapping[str, str],         # input only, immutable
)
```

### SecretVersion

```python
SecretVersion(
    name: str,                     # "projects/*/secrets/*/versions/*"
    create_time: Timestamp,
    destroy_time: Timestamp,       # only when state == DESTROYED
    state: SecretVersion.State,    # ENABLED | DISABLED | DESTROYED
    replication_status: ReplicationStatus,
    etag: str,
    client_specified_payload_checksum: bool,
    scheduled_destroy_time: Timestamp,  # for delayed destroy
    customer_managed_encryption: CustomerManagedEncryptionStatus,
)
```

**SecretVersion.State enum:**
- `STATE_UNSPECIFIED` (0)
- `ENABLED` (1) — can be accessed
- `DISABLED` (2) — cannot be accessed, not destroyed
- `DESTROYED` (3) — data irrevocably deleted

### SecretPayload

```python
SecretPayload(
    data: bytes,            # the secret data, max 64 KiB
    data_crc32c: int,       # optional CRC32C checksum (Int64)
)
```

### Replication

```python
Replication(
    automatic: Replication.Automatic,   # oneof — auto-replicate everywhere
    user_managed: Replication.UserManaged,  # oneof — specific locations
)

Replication.Automatic(
    customer_managed_encryption: CustomerManagedEncryption,  # optional CMEK
)

Replication.UserManaged(
    replicas: MutableSequence[Replication.UserManaged.Replica],
)

Replication.UserManaged.Replica(
    location: str,          # GCP location, e.g. "us-east1"
    customer_managed_encryption: CustomerManagedEncryption,
)
```

### Rotation

```python
Rotation(
    next_rotation_time: Timestamp,  # min 5min future, max 100 years
    rotation_period: Duration,      # min 1h (3600s), max 100 years
)
```
Requires `Secret.topics` to be set. When period is set, next_rotation_time auto-advances.

### CustomerManagedEncryption

```python
CustomerManagedEncryption(
    kms_key_name: str,  # Cloud KMS CryptoKey resource name
)
```

### Topic

```python
Topic(
    name: str,  # Pub/Sub topic: "projects/*/topics/*"
)
```

### AccessSecretVersionResponse

```python
AccessSecretVersionResponse(
    name: str,              # version resource name
    payload: SecretPayload, # the secret data
)
```

---

## Request Types Summary

| Request Type | Required Fields |
|---|---|
| `CreateSecretRequest` | `parent`, `secret_id`, `secret` |
| `AddSecretVersionRequest` | `parent`, `payload` |
| `AccessSecretVersionRequest` | `name` (supports "latest") |
| `GetSecretRequest` | `name` |
| `GetSecretVersionRequest` | `name` (supports "latest") |
| `DeleteSecretRequest` | `name` |
| `UpdateSecretRequest` | `secret`, `update_mask` |
| `DestroySecretVersionRequest` | `name` |
| `DisableSecretVersionRequest` | `name` |
| `EnableSecretVersionRequest` | `name` |
| `ListSecretsRequest` | `parent` + optional `page_size`, `page_token`, `filter` |
| `ListSecretVersionsRequest` | `parent` + optional `page_size`, `page_token`, `filter` |

---

## Resource Name Formats

| Resource | Pattern |
|---|---|
| Project | `projects/{project}` |
| Location | `projects/{project}/locations/{location}` |
| Secret | `projects/{project}/secrets/{secret}` |
| Secret (regional) | `projects/{project}/locations/{location}/secrets/{secret}` |
| SecretVersion | `projects/{project}/secrets/{secret}/versions/{version}` |
| SecretVersion (regional) | `projects/{project}/locations/{location}/secrets/{secret}/versions/{version}` |
| KMS Key | `projects/{project}/locations/{location}/keyRings/{ring}/cryptoKeys/{key}` |
| Pub/Sub Topic | `projects/{project}/topics/{topic}` |

The special version alias `latest` always resolves to the most recently created SecretVersion.

---

## Common Testing Patterns

### Mocking the Client

```python
from unittest.mock import MagicMock, patch
from google.cloud.secretmanager_v1.types import (
    AccessSecretVersionResponse,
    SecretPayload,
)

@pytest.fixture
def mock_sm_client():
    client = MagicMock(spec=secretmanager.SecretManagerServiceClient)
    client.access_secret_version.return_value = AccessSecretVersionResponse(
        name="projects/test/secrets/my-secret/versions/1",
        payload=SecretPayload(data=b"test-value"),
    )
    return client
```

### Patching the Client Constructor

```python
@pytest.fixture
def mock_secretmanager(mock_sm_client):
    with patch("google.cloud.secretmanager.SecretManagerServiceClient") as MockClass:
        MockClass.return_value = mock_sm_client
        yield mock_sm_client
```

### Verifying Secret Access Calls

```python
def test_reads_secret(mock_secretmanager):
    result = my_app.get_config("my-secret")
    mock_secretmanager.access_secret_version.assert_called_once_with(
        name="projects/my-project/secrets/my-secret/versions/latest"
    )
    assert result == "test-value"
```

### Simulating API Errors

```python
from google.api_core.exceptions import NotFound, PermissionDenied

def test_handles_missing_secret(mock_secretmanager):
    mock_secretmanager.access_secret_version.side_effect = NotFound("Secret not found")
    with pytest.raises(NotFound):
        my_app.get_config("nonexistent")

def test_handles_permission_denied(mock_secretmanager):
    mock_secretmanager.access_secret_version.side_effect = PermissionDenied("Access denied")
    with pytest.raises(PermissionDenied):
        my_app.get_config("restricted")
```

### Common google.api_core.exceptions for Secret Manager

- `NotFound` (404) — secret or version doesn't exist
- `AlreadyExists` (409) — secret_id already taken
- `PermissionDenied` (403) — insufficient IAM permissions
- `FailedPrecondition` (400) — e.g. destroying an already-destroyed version
- `InvalidArgument` (400) — bad request parameters
- `ResourceExhausted` (429) — quota exceeded
- `DeadlineExceeded` (504) — timeout
