import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from firefly.utils.crypto import (
    AESGCMCrypto,
    MD5Hasher,
    RSACrypto,
    aes_gcm_decrypt,
    aes_gcm_encrypt,
    md5_digest,
)


def test_md5_salt_order_matches_go_semantics() -> None:
    hasher = MD5Hasher()

    assert md5_digest("input", salt="salt") == "9b4e42d4547843833f4e0f85d8cd4be7"
    assert hasher.compare("input", "9b4e42d4547843833f4e0f85d8cd4be7", salt="salt")


def test_aes_gcm_round_trip_with_nonce_prefix() -> None:
    key = b"0" * 32

    encrypted = aes_gcm_encrypt(b"secret", key, nonce=b"1" * 12)

    assert encrypted.startswith(b"1" * 12)
    assert aes_gcm_decrypt(encrypted, key) == b"secret"
    assert AESGCMCrypto().decrypt(AESGCMCrypto().encrypt(b"x", key), key) == b"x"


def test_aes_gcm_rejects_short_ciphertext() -> None:
    with pytest.raises(ValueError, match="ciphertext too short"):
        aes_gcm_decrypt(b"short", b"0" * 32)


def test_rsa_encrypt_decrypt_and_sign_verify() -> None:
    private_pem, public_pem = _generate_rsa_key_pair()
    crypto = RSACrypto()

    encrypted = crypto.encrypt(b"message", public_pem)
    signature = crypto.sign(b"message", private_pem)

    assert crypto.decrypt(encrypted, private_pem) == b"message"
    assert crypto.verify(b"message", signature, public_pem)
    assert not crypto.verify(b"tampered", signature, public_pem)


def _generate_rsa_key_pair() -> tuple[bytes, bytes]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem
