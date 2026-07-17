import pytest

from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_password_produces_verifiable_hash():
    hashed = hash_password("correct-horse-battery-staple")
    assert hashed != "correct-horse-battery-staple"
    assert verify_password("correct-horse-battery-staple", hashed)


def test_verify_password_rejects_wrong_password():
    hashed = hash_password("correct-horse-battery-staple")
    assert not verify_password("wrong-password", hashed)


def test_access_token_round_trip():
    token = create_access_token("user-123")
    subject = decode_token(token, expected_type="access")
    assert subject == "user-123"


def test_refresh_token_round_trip():
    token = create_refresh_token("user-456")
    subject = decode_token(token, expected_type="refresh")
    assert subject == "user-456"


def test_access_token_rejected_as_refresh_token():
    token = create_access_token("user-123")
    with pytest.raises(TokenError):
        decode_token(token, expected_type="refresh")


def test_garbage_token_raises_token_error():
    with pytest.raises(TokenError):
        decode_token("not-a-real-token", expected_type="access")
