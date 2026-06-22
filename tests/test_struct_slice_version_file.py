from dataclasses import dataclass
from pathlib import Path

import pytest

from firefly.utils.file import read_remote_file, write_local_file
from firefly.utils.slicex import diff_slice, filter_slice
from firefly.utils.structx import diff_struct, struct_convert, to_mapping
from firefly.utils.version import Version, parse_version


@dataclass
class Source:
    name: str
    count: int
    extra: str = "ignored"


@dataclass
class Target:
    name: str
    count: int


def test_slice_helpers_preserve_order_and_filter_by_index() -> None:
    added, removed = diff_slice(["a", "b", "b"], ["b", "c", "c", "d"])

    assert added == ["c", "d"]
    assert removed == ["a"]
    assert filter_slice(["a", "b", "c"], lambda index, _item: index % 2 == 0) == ["a", "c"]


def test_struct_convert_and_diff() -> None:
    source = Source(name="cache", count=1)
    target = struct_convert(source, Target)

    assert target == Target(name="cache", count=1)
    assert to_mapping(target) == {"name": "cache", "count": 1}
    assert diff_struct(Target("cache", 1), Target("cache", 2)) == {"count": 2}
    assert diff_struct(Target("cache", 1), Target("api", 2), ignore=("count",)) == {"name": "api"}


def test_version_parse_increment_and_compare() -> None:
    version = parse_version("v1.99.99")

    assert str(version.increment()) == "v2.0.0"
    assert version.compare(Version(1, 0, 0)) == 1
    assert parse_version("1.0.0") == Version(1, 0, 0)
    with pytest.raises(ValueError, match="invalid version"):
        parse_version("1.0")


def test_local_file_write_and_file_url_read(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "payload.txt"

    write_local_file(target, b"payload")

    assert target.read_bytes() == b"payload"
    assert read_remote_file(target.as_uri()) == b"payload"
