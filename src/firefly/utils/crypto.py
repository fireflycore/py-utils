"""加密与签名工具，覆盖 Go go-utils/crypto 的可测核心能力。"""

from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

AES_KEY_SIZES = {16, 24, 32}


@dataclass(frozen=True, slots=True)
class MD5Hasher:
    """MD5 指纹工具；只建议用于非安全敏感场景。"""

    def encrypt(self, input_value: str | bytes, salt: str | bytes = b"") -> str:
        """计算 32 位十六进制 MD5；salt 会放在 input 前面。"""

        return md5_digest(input_value, salt=salt)

    def compare(self, input_value: str | bytes, expected_hash: str, salt: str | bytes = b"") -> bool:
        """常量时间比较 MD5，避免普通字符串比较暴露细微时间差。"""

        return hmac.compare_digest(self.encrypt(input_value, salt), expected_hash)


@dataclass(frozen=True, slots=True)
class AESGCMCrypto:
    """AES-GCM 加解密工具，返回格式与 Go 版本一致为 nonce + ciphertext。"""

    def encrypt(self, data: bytes, key: bytes) -> bytes:
        """使用随机 nonce 加密数据；key 必须是 16、24 或 32 字节。"""

        return aes_gcm_encrypt(data, key)

    def decrypt(self, data: bytes, key: bytes) -> bytes:
        """解密 nonce + ciphertext；认证失败时抛出 cryptography 异常。"""

        return aes_gcm_decrypt(data, key)


@dataclass(frozen=True, slots=True)
class RSACrypto:
    """RSA 工具，提供 OAEP 加解密与 PSS 签验。"""

    def encrypt(self, data: bytes, public_key_pem: bytes | str) -> bytes:
        """使用 PEM 公钥进行 RSA-OAEP(SHA256) 加密。"""

        return rsa_encrypt(data, public_key_pem)

    def decrypt(self, data: bytes, private_key_pem: bytes | str) -> bytes:
        """使用 PEM 私钥进行 RSA-OAEP(SHA256) 解密。"""

        return rsa_decrypt(data, private_key_pem)

    def sign(self, data: bytes, private_key_pem: bytes | str) -> bytes:
        """使用 RSA-PSS(SHA256) 生成签名。"""

        return rsa_sign(data, private_key_pem)

    def verify(self, data: bytes, signature: bytes, public_key_pem: bytes | str) -> bool:
        """验证 RSA-PSS(SHA256) 签名，失败返回 False。"""

        return rsa_verify(data, signature, public_key_pem)


def md5_digest(input_value: str | bytes, *, salt: str | bytes = b"") -> str:
    """计算 MD5 十六进制摘要；对齐 Go 版本 salt + input 的写入顺序。"""

    digest = hashlib.md5(usedforsecurity=False)
    # 先写 salt，再写 input，便于和 Go MD5.Encrypt(input, key) 兼容。
    digest.update(_to_bytes(salt))
    digest.update(_to_bytes(input_value))
    return digest.hexdigest()


def aes_gcm_encrypt(
    data: bytes,
    key: bytes,
    *,
    nonce: bytes | None = None,
    aad: bytes | None = None,
) -> bytes:
    """AES-GCM 加密；默认生成 12 字节 nonce 并拼在密文前。"""

    _validate_aes_key(key)
    # 12 字节是 GCM 推荐 nonce 长度，也和 cryptography 的快捷路径一致。
    actual_nonce = nonce if nonce is not None else os.urandom(12)
    if len(actual_nonce) != 12:
        raise ValueError("AES-GCM nonce must be 12 bytes")
    return actual_nonce + AESGCM(key).encrypt(actual_nonce, data, aad)


def aes_gcm_decrypt(data: bytes, key: bytes, *, aad: bytes | None = None) -> bytes:
    """AES-GCM 解密；输入必须是 aes_gcm_encrypt 返回的 nonce + ciphertext。"""

    _validate_aes_key(key)
    nonce_size = 12
    # GCM 密文至少包含 nonce 和 16 字节认证标签，太短直接拒绝。
    if len(data) < nonce_size + 16:
        raise ValueError("ciphertext too short")
    nonce = data[:nonce_size]
    ciphertext = data[nonce_size:]
    return AESGCM(key).decrypt(nonce, ciphertext, aad)


def rsa_encrypt(data: bytes, public_key_pem: bytes | str) -> bytes:
    """使用 RSA 公钥按 OAEP(SHA256) 加密小块数据。"""

    public_key = _load_rsa_public_key(public_key_pem)
    return public_key.encrypt(
        data,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )


def rsa_decrypt(data: bytes, private_key_pem: bytes | str) -> bytes:
    """使用 RSA 私钥按 OAEP(SHA256) 解密数据。"""

    private_key = _load_rsa_private_key(private_key_pem)
    return private_key.decrypt(
        data,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )


def rsa_sign(data: bytes, private_key_pem: bytes | str) -> bytes:
    """使用 RSA-PSS(SHA256) 签名；适合认证消息完整性。"""

    private_key = _load_rsa_private_key(private_key_pem)
    return private_key.sign(
        data,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH,
        ),
        hashes.SHA256(),
    )


def rsa_verify(data: bytes, signature: bytes, public_key_pem: bytes | str) -> bool:
    """验证 RSA-PSS(SHA256) 签名；签名错误返回 False 而非抛异常。"""

    public_key = _load_rsa_public_key(public_key_pem)
    try:
        public_key.verify(
            signature,
            data,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )
    except InvalidSignature:
        return False
    return True


def _validate_aes_key(key: bytes) -> None:
    # AES 只接受 128/192/256 bit 密钥，提前校验能给调用方更稳定的错误。
    if len(key) not in AES_KEY_SIZES:
        raise ValueError("AES key must be 16, 24, or 32 bytes")


def _load_rsa_public_key(public_key_pem: bytes | str) -> rsa.RSAPublicKey:
    # 仅接受 RSA 公钥，避免误把 EC/Ed25519 等密钥传入后得到不清晰错误。
    key = serialization.load_pem_public_key(_to_bytes(public_key_pem))
    if not isinstance(key, rsa.RSAPublicKey):
        raise TypeError("not an RSA public key")
    return key


def _load_rsa_private_key(private_key_pem: bytes | str) -> rsa.RSAPrivateKey:
    # Go 版本使用未加密 PKCS#1 私钥；Python 这里兼容 cryptography 支持的 PEM 私钥。
    key = serialization.load_pem_private_key(_to_bytes(private_key_pem), password=None)
    if not isinstance(key, rsa.RSAPrivateKey):
        raise TypeError("not an RSA private key")
    return key


def _to_bytes(value: str | bytes) -> bytes:
    # str 统一用 UTF-8，避免不同平台默认编码造成摘要或签名不一致。
    if isinstance(value, bytes):
        return value
    return value.encode("utf-8")
