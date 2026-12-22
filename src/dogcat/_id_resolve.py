"""Shared partial-ID resolution for issues and proposals.

Both :class:`dogcat.storage.JSONLStorage` and :class:`dogcat.inbox.InboxStorage`
need to map a partial id (e.g. ``"3hup"`` or ``"dogcat-inbox-4kzj"``) to a full
id from a known set. The algorithm is identical:

1. an exact match is returned,
2. then any id whose suffix or hash-segment matches the input,
3. >1 match raises with a unified ambiguity message.

Uses :py:meth:`str.rsplit` so multi-segment full ids like
``"dogcat-inbox-X"`` resolve correctly. (The inbox always had ``rsplit`` and
storage had ``split`` — they would diverge for any namespace containing a
hyphen. This helper picks the safe variant for both.)
"""

from __future__ import annotations

from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from collections.abc import Iterable

TRAILING_PUNCTUATION = ":.,;!?)]}'\""
"""Characters stripped from the end of a partial id before matching.

An id copied out of a terminal pane or a sentence can include the characters that
followed it. Generated ids are base36 joined to a namespace by hyphens (see
:func:`dogcat.idgen.generate_hash_id`), so none of these can end a real id and
stripping them cannot shadow a match. Hyphen is deliberately absent — it
separates namespace from hash.
"""


def resolve_partial_id(
    partial_id: str,
    ids: Iterable[str],
    *,
    kind: str = "ids",
) -> str | None:
    """Resolve ``partial_id`` against ``ids``.

    Args:
        partial_id: Full or partial id (the hash or its last characters). Trailing
            punctuation is stripped — see :data:`TRAILING_PUNCTUATION`.
        ids: All candidate full ids.
        kind: Plural noun used in the ambiguity error (e.g. ``"issues"``,
            ``"proposals"``).

    Returns:
        The full id, or ``None`` if no match.

    Raises:
        ValueError: If ``partial_id`` matches more than one id.
    """
    partial_id = partial_id.rstrip(TRAILING_PUNCTUATION)

    if not partial_id or not partial_id.strip():
        return None

    # Callers pass a whole store's key view (``LazyIssueMap``, the inbox's
    # proposal dict), and internal references are almost always full ids, so
    # copying every key into a set before the exact-match test made each
    # resolve O(n). Sets and mappings answer membership in O(1) and re-iterate
    # for the fallback scan; anything else may be a one-shot iterator, which
    # the membership test would consume, so it still gets copied.
    candidates: Iterable[str] = (
        cast("Iterable[str]", ids)
        if isinstance(ids, (AbstractSet, Mapping))
        else set(ids)
    )

    if partial_id in candidates:
        return partial_id

    matches = [
        full_id
        for full_id in candidates
        if full_id.endswith(partial_id) or full_id.rsplit("-", 1)[-1] == partial_id
    ]

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        sample = ", ".join(sorted(matches)[:5])
        suffix = f" and {len(matches) - 5} more" if len(matches) > 5 else ""
        msg = (
            f"Ambiguous partial ID '{partial_id}' "
            f"matches {len(matches)} {kind}: {sample}{suffix}"
        )
        raise ValueError(msg)

    return None
