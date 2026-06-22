"""语义化版本辅助工具。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import total_ordering


@total_ordering
@dataclass(slots=True)
class Version:
    """三段式版本号，字符串格式固定为 v{major}.{minor}.{patch}。"""

    # major 表示不兼容 API 修改。
    major: int
    # minor 表示向下兼容的功能新增。
    minor: int
    # patch 表示向下兼容的问题修正。
    patch: int

    def __post_init__(self) -> None:
        # 版本号不接受负数，避免排序和展示出现非 SemVer 形态。
        if self.major < 0 or self.minor < 0 or self.patch < 0:
            raise ValueError("version parts must be non-negative")

    def __str__(self) -> str:
        return f"v{self.major}.{self.minor}.{self.patch}"

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self._parts() < other._parts()

    def increment(self) -> "Version":
        """修订号加一；满 100 进位到 minor，再满 100 进位到 major。"""

        self.patch += 1
        if self.patch == 100:
            self.patch = 0
            self.minor += 1
            if self.minor == 100:
                self.minor = 0
                self.major += 1
        return self

    def compare(self, other: "Version") -> int:
        """比较两个版本；返回 1、0、-1。"""

        if self > other:
            return 1
        if self < other:
            return -1
        return 0

    def _parts(self) -> tuple[int, int, int]:
        return self.major, self.minor, self.patch


def parse_version(version: str) -> Version:
    """解析 v1.2.3 或 1.2.3；格式不正确时抛出 ValueError。"""

    raw = version.removeprefix("v")
    parts = raw.split(".")
    if len(parts) != 3:
        raise ValueError(f"invalid version: {version}")
    try:
        major, minor, patch = (int(part) for part in parts)
    except ValueError as exc:
        raise ValueError(f"invalid version: {version}") from exc
    return Version(major=major, minor=minor, patch=patch)
