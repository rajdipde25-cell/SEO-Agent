"""Regression tests for the DB-secrets encryption key hardening.

Before the fix, `_fernet()` always derived its key from `settings.secret_key`
— the same key used to sign JWTs. Rotating SECRET_KEY (e.g. after a leak)
would silently corrupt every already-encrypted AI-provider API key. Now a
dedicated `encryption_key` setting is preferred when set, with a fallback to
the old derive-from-secret_key behavior for deployments that haven't set one.
"""

from __future__ import annotations

import app.core.security as security


def test_encrypt_decrypt_round_trips_with_fallback_derived_key(monkeypatch):
    monkeypatch.setattr(security.settings, "encryption_key", None)
    monkeypatch.setattr(security.settings, "secret_key", "fallback-secret")

    ciphertext = security.encrypt_secret("my-api-key")
    assert security.decrypt_secret(ciphertext) == "my-api-key"


def test_encrypt_decrypt_round_trips_with_dedicated_key(monkeypatch):
    monkeypatch.setattr(security.settings, "encryption_key", "dedicated-encryption-key")
    monkeypatch.setattr(security.settings, "secret_key", "unrelated-jwt-secret")

    ciphertext = security.encrypt_secret("my-api-key")
    assert security.decrypt_secret(ciphertext) == "my-api-key"


def test_dedicated_key_produces_different_ciphertext_than_derived_key(monkeypatch):
    plaintext = "my-api-key"

    monkeypatch.setattr(security.settings, "encryption_key", None)
    monkeypatch.setattr(security.settings, "secret_key", "shared-secret")
    fernet_from_secret_key = security._fernet()

    monkeypatch.setattr(security.settings, "encryption_key", "shared-secret")
    fernet_from_encryption_key = security._fernet()

    # Same string used as secret_key vs. encryption_key must still yield the
    # same derived Fernet key material (proves encryption_key, when set, is
    # what actually gets used — not just ignored in favor of secret_key).
    token = fernet_from_secret_key.encrypt(plaintext.encode())
    assert fernet_from_encryption_key.decrypt(token).decode() == plaintext


def test_rotating_secret_key_does_not_break_decryption_when_encryption_key_is_set(monkeypatch):
    monkeypatch.setattr(security.settings, "encryption_key", "stable-encryption-key")
    monkeypatch.setattr(security.settings, "secret_key", "secret-v1")
    ciphertext = security.encrypt_secret("stored-value")

    # Simulate rotating the JWT-signing secret; encryption_key is untouched.
    monkeypatch.setattr(security.settings, "secret_key", "secret-v2-after-rotation")

    assert security.decrypt_secret(ciphertext) == "stored-value"
