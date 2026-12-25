"""Tests for ``--shard``, with which CI divides the browser tests between jobs."""

from __future__ import annotations

import pytest
from conftest import split_shard


@pytest.mark.parametrize("total", [0, 1, 7, 8])
def test_every_item_is_in_one_shard(total: int) -> None:
    """The shards have every item once, and differ by one item at most."""
    items = list(range(total))
    shards = [split_shard(items, f"{i}/3") for i in (1, 2, 3)]

    assert sorted(n for kept, _ in shards for n in kept) == items
    assert all(sorted(kept + others) == items for kept, others in shards)
    sizes = [len(kept) for kept, _ in shards]
    assert max(sizes) - min(sizes) <= 1


@pytest.mark.parametrize("shard", ["0/2", "3/2", "1", "a/b", "1/2/3"])
def test_invalid_shard_is_refused(shard: str) -> None:
    """A wrong value stops the run, which would otherwise pass without tests."""
    with pytest.raises(pytest.UsageError, match="--shard"):
        split_shard([1, 2], shard)
