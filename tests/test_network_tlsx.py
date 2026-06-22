import pytest

from firefly.utils.network import join_host_port, split_host_port
from firefly.utils.tlsx import TLSConfig, build_ssl_context


def test_split_host_port_defaults_and_ipv6() -> None:
    assert split_host_port("localhost").host == "localhost"
    assert split_host_port("localhost").port == "6379"
    assert split_host_port("localhost:6380").port == "6380"
    assert split_host_port("[::1]:6381").host == "::1"
    assert split_host_port("::1").port == "6379"
    assert join_host_port("::1", "6380") == "[::1]:6380"


def test_split_host_port_rejects_invalid_address() -> None:
    with pytest.raises(ValueError, match="empty address"):
        split_host_port("")
    with pytest.raises(ValueError, match="invalid port"):
        split_host_port("localhost:abc")
    with pytest.raises(ValueError, match="empty host"):
        split_host_port(":6379")


def test_incomplete_tls_config_is_disabled() -> None:
    assert TLSConfig(ca_cert="ca.pem").is_complete() is False
    assert build_ssl_context(None) == (None, False)
    assert build_ssl_context(TLSConfig(ca_cert="ca.pem")) == (None, False)
