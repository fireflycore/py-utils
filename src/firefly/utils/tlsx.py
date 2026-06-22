"""TLS 配置模型，复刻 Go go-utils/tlsx 的启用边界。"""

from __future__ import annotations

import ssl
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class TLSConfig:
    """双向 TLS 证书配置；三个字段齐全才认为启用 TLS。"""

    # ca_cert 是服务端证书链的信任根文件路径。
    ca_cert: str = ""
    # client_cert 是客户端证书文件路径。
    client_cert: str = ""
    # client_cert_key 是客户端证书私钥文件路径。
    client_cert_key: str = ""

    def is_complete(self) -> bool:
        """判断 TLS 是否启用；空配置或字段不完整都视为未启用。"""

        return bool(self.ca_cert and self.client_cert and self.client_cert_key)


def build_ssl_context(config: TLSConfig | None) -> tuple[ssl.SSLContext | None, bool]:
    """从 TLSConfig 构造 SSLContext；未启用时返回 (None, False)。"""

    if config is None or not config.is_complete():
        return None, False

    # 所有文件路径先做存在性校验，错误信息比 ssl 内部异常更直观。
    ca_cert = _require_file(config.ca_cert, "ca_cert")
    client_cert = _require_file(config.client_cert, "client_cert")
    client_key = _require_file(config.client_cert_key, "client_cert_key")

    context = ssl.create_default_context(cafile=str(ca_cert))
    # 双向 TLS 需要加载客户端证书和私钥。
    context.load_cert_chain(certfile=str(client_cert), keyfile=str(client_key))
    return context, True


def _require_file(path: str, field_name: str) -> Path:
    # Path.is_file 同时排除目录，避免把目录传给 ssl 时出现晦涩错误。
    candidate = Path(path)
    if not candidate.is_file():
        raise FileNotFoundError(f"{field_name} does not exist: {path}")
    return candidate
