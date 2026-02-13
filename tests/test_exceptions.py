"""Tests for exception classes."""

from pytest_gcpsecretmanager.exceptions import (
    AlreadyExists,
    DeadlineExceeded,
    FailedPrecondition,
    InvalidArgument,
    NotFound,
    PermissionDenied,
    ResourceExhausted,
)


def test_not_found_is_exception():
    exc = NotFound("missing")
    assert isinstance(exc, Exception)
    assert "missing" in str(exc)


def test_already_exists():
    exc = AlreadyExists("dup")
    assert isinstance(exc, Exception)


def test_permission_denied():
    exc = PermissionDenied("denied")
    assert isinstance(exc, Exception)


def test_failed_precondition():
    exc = FailedPrecondition("bad state")
    assert isinstance(exc, Exception)


def test_invalid_argument():
    exc = InvalidArgument("bad arg")
    assert isinstance(exc, Exception)


def test_resource_exhausted():
    exc = ResourceExhausted("rate limited")
    assert isinstance(exc, Exception)


def test_deadline_exceeded():
    exc = DeadlineExceeded("timeout")
    assert isinstance(exc, Exception)
