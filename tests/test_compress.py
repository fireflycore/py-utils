import pytest

from firefly.utils.compress import compress_bytes, decompress_bytes, new_gzip


def test_gzip_round_trip() -> None:
    compressor = new_gzip()

    compressed = compressor.compress(b"firefly" * 8)

    assert compressed != b"firefly" * 8
    assert compressor.decompress(compressed) == b"firefly" * 8


def test_convenience_round_trip() -> None:
    compressed = compress_bytes(b"payload", "gzip")

    assert decompress_bytes(compressed, "gzip") == b"payload"


def test_zstd_without_dependency_can_fallback_to_gzip() -> None:
    compressed = compress_bytes(b"payload", "zstd", zstd_fallback="gzip")

    assert decompress_bytes(compressed, "zstd", zstd_fallback="gzip") == b"payload"


def test_invalid_gzip_level() -> None:
    with pytest.raises(ValueError, match="compresslevel"):
        new_gzip(compresslevel=10).compress(b"x")
