"""结构对象转换与差异比较。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, fields, is_dataclass
from typing import TypeVar, cast

T = TypeVar("T")


def to_mapping(value: object) -> dict[str, object]:
    """把 dataclass、mapping 或普通对象转换为字符串键字典。"""

    if is_dataclass(value) and not isinstance(value, type):
        # dataclass 使用 asdict 深拷贝，避免调用方修改返回值影响原对象。
        return cast(dict[str, object], asdict(value))
    if isinstance(value, Mapping):
        # Go 版本通过 JSON 转换；Python 这里统一把 key 规范成 str。
        return {str(key): item for key, item in value.items()}
    try:
        raw = vars(value)
    except TypeError as exc:
        raise TypeError("value cannot be converted to mapping") from exc
    # 普通对象只导出公开属性，避免把内部状态意外暴露给转换逻辑。
    return {key: item for key, item in raw.items() if not key.startswith("_")}


def struct_convert(source: object, target_type: type[T]) -> T:
    """按同名字段把 source 转换为 target_type。"""

    data = to_mapping(source)
    if is_dataclass(target_type):
        allowed = {field.name for field in fields(target_type)}
        # dataclass 只传目标字段，允许 source 带有额外字段。
        return target_type(**{key: value for key, value in data.items() if key in allowed})
    # 非 dataclass 目标交给其构造函数处理，保留 Python 自身的类型错误。
    return target_type(**data)


def diff_struct(
    old: object,
    new: object,
    *,
    ignore: set[str] | list[str] | tuple[str, ...] = (),
) -> dict[str, object]:
    """比较两个结构对象，返回 new 中发生变化的字段和值。"""

    old_map = to_mapping(old)
    new_map = to_mapping(new)
    ignored = set(ignore)
    diff: dict[str, object] = {}
    for key, new_value in new_map.items():
        # Go 版本只比较 old 中存在的字段；缺失字段跳过而不是报错。
        if key in ignored or key not in old_map:
            continue
        if old_map[key] != new_value:
            diff[key] = new_value
    return diff
