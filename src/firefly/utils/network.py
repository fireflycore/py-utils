"""网络地址辅助函数。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HostPort:
    """拆分后的 host/port 结果。"""

    host: str
    port: str


def split_host_port(address: str, default_port: str = "6379") -> HostPort:
    """拆分地址；未提供端口时返回 default_port。"""

    raw = address.strip()
    # 空地址没有可推断 host，直接视为配置错误。
    if raw == "":
        raise ValueError("empty address")
    _validate_port(default_port)

    if raw.startswith("["):
        return _split_bracket_ipv6(raw, default_port)

    colon_count = raw.count(":")
    if colon_count == 0:
        return HostPort(host=raw, port=default_port)
    if colon_count == 1:
        host, port = raw.rsplit(":", 1)
        # ":6379" 这类地址缺 host，避免静默连接到空主机。
        if host.strip() == "":
            raise ValueError("empty host")
        actual_port = port or default_port
        _validate_port(actual_port)
        return HostPort(host=host, port=actual_port)

    # 多个冒号且未加方括号时按 IPv6 host 处理，端口使用默认值。
    return HostPort(host=raw, port=default_port)


def join_host_port(host: str, port: str | int) -> str:
    """组合 host/port；IPv6 host 会自动加方括号。"""

    actual_port = str(port)
    _validate_port(actual_port)
    if host.strip() == "":
        raise ValueError("empty host")
    if ":" in host and not host.startswith("["):
        return f"[{host}]:{actual_port}"
    return f"{host}:{actual_port}"


def _split_bracket_ipv6(address: str, default_port: str) -> HostPort:
    # 方括号形式用于 IPv6 携带端口，例如 [::1]:6379。
    end = address.find("]")
    if end == -1:
        raise ValueError("invalid bracketed host")
    host = address[1:end]
    if host == "":
        raise ValueError("empty host")
    remainder = address[end + 1 :]
    if remainder == "":
        return HostPort(host=host, port=default_port)
    if not remainder.startswith(":"):
        raise ValueError("invalid host port separator")
    port = remainder[1:] or default_port
    _validate_port(port)
    return HostPort(host=host, port=port)


def _validate_port(port: str) -> None:
    # 仅做数字和 TCP 范围校验，避免服务名等隐式解析导致行为不稳定。
    if not port.isdigit():
        raise ValueError(f"invalid port: {port}")
    value = int(port)
    if value < 0 or value > 65535:
        raise ValueError(f"port out of range: {port}")
