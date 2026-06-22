"""文件读写辅助函数。"""

from __future__ import annotations

from pathlib import Path
from typing import cast
from urllib.request import urlopen


def read_remote_file(url: str, *, timeout: float = 10.0, max_bytes: int | None = None) -> bytes:
    """读取远程文件内容；会一次性载入内存。"""

    with urlopen(url, timeout=timeout) as response:
        # HTTP 响应需要检查状态码；file:// 等响应没有 status 时按成功处理。
        status = getattr(response, "status", 200)
        reason = getattr(response, "reason", "")
        if status is not None and (status < 200 or status >= 300):
            raise OSError(f"failed to read remote file: status={status} {reason}")
        data = cast(bytes, response.read(max_bytes + 1 if max_bytes is not None else -1))
    # max_bytes 是调用方的内存保护阈值，超过则拒绝返回截断数据。
    if max_bytes is not None and len(data) > max_bytes:
        raise ValueError("remote file exceeds max_bytes")
    return data


def write_local_file(path: str | Path, data: bytes, *, mode: int = 0o666) -> None:
    """写入本地文件；父目录不存在时自动创建，已存在文件会覆盖。"""

    target = Path(path)
    if target.parent != Path("."):
        target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    # pathlib.write_bytes 不接受 mode，写完后显式 chmod 保留 Go 版本 0666 语义。
    target.chmod(mode)
