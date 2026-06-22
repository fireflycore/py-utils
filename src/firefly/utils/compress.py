"""内存型压缩工具，语义对齐 Go go-utils/compress 的首期能力。"""

from __future__ import annotations

import gzip
from dataclasses import dataclass
from importlib import import_module
from typing import Any, Literal, Protocol, cast, runtime_checkable

CompressionAlgorithm = Literal["gzip", "zstd"]


@runtime_checkable
class Compressor(Protocol):
    """压缩器公共协议，输入输出都使用完整字节块。"""

    def compress(self, data: bytes) -> bytes:
        """压缩原始字节；该 API 会一次性把输入和输出放在内存中。"""

    def decompress(self, data: bytes) -> bytes:
        """解压压缩字节；数据损坏时透传底层异常。"""


@dataclass(frozen=True, slots=True)
class GzipCompressor:
    """gzip 压缩器，使用 Python 标准库实现。"""

    compresslevel: int = 9

    def compress(self, data: bytes) -> bytes:
        # compresslevel 仅允许 gzip 标准范围，避免底层异常信息不够直观。
        if not 0 <= self.compresslevel <= 9:
            raise ValueError("gzip compresslevel must be between 0 and 9")
        return gzip.compress(data, compresslevel=self.compresslevel)

    def decompress(self, data: bytes) -> bytes:
        # gzip.decompress 会校验 gzip 头和 CRC，坏数据会抛出 OSError。
        return gzip.decompress(data)


@dataclass(frozen=True, slots=True)
class ZstdCompressor:
    """zstd 压缩器；未安装 zstandard 时会给出明确错误。"""

    level: int = 3

    def compress(self, data: bytes) -> bytes:
        # zstandard 不是首期强依赖，按需加载能让 gzip 场景保持轻量。
        zstandard = _load_zstandard()
        compressor = zstandard.ZstdCompressor(level=self.level)
        return cast(bytes, compressor.compress(data))

    def decompress(self, data: bytes) -> bytes:
        # max_output_size 不做硬限制，调用方需要自行避免超大数据进入内存。
        zstandard = _load_zstandard()
        decompressor = zstandard.ZstdDecompressor()
        return cast(bytes, decompressor.decompress(data))


def new_gzip(*, compresslevel: int = 9) -> Compressor:
    """创建 gzip 压缩器；命名保留 Go 版本 NewGZIP 的直观语义。"""

    return GzipCompressor(compresslevel=compresslevel)


def new_zstd(*, level: int = 3) -> Compressor:
    """创建 zstd 压缩器；真正压缩时才要求安装 `zstandard`。"""

    return ZstdCompressor(level=level)


def get_compressor(
    algorithm: CompressionAlgorithm,
    *,
    zstd_fallback: CompressionAlgorithm | None = None,
) -> Compressor:
    """按算法名创建压缩器；zstd 缺依赖时可显式降级到 gzip。"""

    if algorithm == "gzip":
        return new_gzip()
    if algorithm == "zstd":
        if _has_zstandard():
            return new_zstd()
        # 降级必须由调用方显式选择，避免把非 zstd 数据误标为 zstd。
        if zstd_fallback == "gzip":
            return new_gzip()
        raise RuntimeError("zstd support requires installing the 'zstandard' package")
    raise ValueError(f"unsupported compression algorithm: {algorithm}")


def compress_bytes(
    data: bytes,
    algorithm: CompressionAlgorithm = "gzip",
    *,
    zstd_fallback: CompressionAlgorithm | None = None,
) -> bytes:
    """便捷压缩函数，适合一次性处理小块数据。"""

    return get_compressor(algorithm, zstd_fallback=zstd_fallback).compress(data)


def decompress_bytes(
    data: bytes,
    algorithm: CompressionAlgorithm = "gzip",
    *,
    zstd_fallback: CompressionAlgorithm | None = None,
) -> bytes:
    """便捷解压函数；算法必须和压缩时一致。"""

    return get_compressor(algorithm, zstd_fallback=zstd_fallback).decompress(data)


def _has_zstandard() -> bool:
    # 用独立探测函数方便测试，也避免导入失败污染模块加载。
    try:
        _load_zstandard()
    except ModuleNotFoundError:
        return False
    return True


def _load_zstandard() -> Any:
    # 返回 Any 是为了不把可选依赖的类型桩变成硬约束。
    return import_module("zstandard")
