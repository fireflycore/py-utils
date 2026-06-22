"""切片/列表辅助函数。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TypeVar

T = TypeVar("T")


def diff_slice(old: Iterable[T], new: Iterable[T]) -> tuple[list[T], list[T]]:
    """比较两个序列，返回新增和删除元素；顺序按输入首次出现保留。"""

    old_items = list(old)
    new_items = list(new)
    old_set = set(old_items)
    new_set = set(new_items)

    added: list[T] = []
    added_seen: set[T] = set()
    for item in new_items:
        # new 中存在、old 中不存在，且尚未记录过时才加入新增列表。
        if item not in old_set and item not in added_seen:
            added.append(item)
            added_seen.add(item)

    removed: list[T] = []
    removed_seen: set[T] = set()
    for item in old_items:
        # old 中存在、new 中不存在，且尚未记录过时才加入删除列表。
        if item not in new_set and item not in removed_seen:
            removed.append(item)
            removed_seen.add(item)

    return added, removed


def filter_slice(items: Iterable[T], predicate: Callable[[int, T], bool]) -> list[T]:
    """按索引和值过滤序列；predicate 返回 True 时保留。"""

    return [item for index, item in enumerate(items) if predicate(index, item)]
