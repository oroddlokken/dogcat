"""Atomic file primitives for the JSONL append-only store.

:class:`dogcat.storage.JSONLStorage` uses one durability pattern for every
rewrite: write to a tempfile in the same directory, fsync, then ``replace()`` the
target. Keeping it here gives one place to harden it (e.g. adding a directory-fsync
after the rename).

Locking is left to the caller: ``JSONLStorage`` re-uses the lock from ``_append``
into ``_save_locked``.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from pathlib import Path
from typing import IO, TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence


def atomic_rewrite_jsonl(
    target: Path,
    dogcats_dir: Path,
    write_fn: Callable[[IO[bytes]], int],
) -> int:
    """Rewrite ``target`` atomically via a tempfile in ``dogcats_dir``.

    ``write_fn`` receives an open binary file handle, writes records to it,
    and returns the number of lines written. After fsync, the tempfile is
    renamed onto ``target``. On any failure the tempfile is unlinked.

    Raises:
        RuntimeError: Wrapping any ``OSError`` from the write, fsync or
            rename, with the original attached via ``from``. A caller that
            guards a save with ``except OSError`` catches nothing here.
    """
    # Capture the existing mode of ``target`` BEFORE we write, so the tempfile rename
    # does not, without a message, change a 0644-shared file to 0600
    # (NamedTemporaryFile's default mode). Without this, a shared .dogcats becomes
    # inaccessible to everyone except the writer after the first compaction.
    target_mode: int | None = None
    try:
        if target.exists():
            target_mode = target.stat().st_mode & 0o7777
    except OSError:
        target_mode = None

    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=dogcats_dir,
        delete=False,
        suffix=".jsonl",
    ) as tmp_file:
        tmp_path = Path(tmp_file.name)
        try:
            line_count = write_fn(tmp_file)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        except Exception as e:
            tmp_path.unlink(missing_ok=True)
            msg = f"Failed to write to temporary file: {e}"
            raise RuntimeError(msg) from e

    if target_mode is not None:
        # Best-effort — proceed with the rename even if the chmod
        # fails; the alternative is failing the whole save.
        with contextlib.suppress(OSError):
            tmp_path.chmod(target_mode)

    try:
        tmp_path.replace(target)
    except OSError as e:
        tmp_path.unlink(missing_ok=True)
        msg = f"Failed to write {target.name}: {e}"
        raise RuntimeError(msg) from e

    return line_count


def append_jsonl_payload(target: Path, payload: bytes) -> None:
    r"""Append ``payload`` to ``target`` with a trailing-newline guard.

    If ``target`` exists and its last byte is not ``\n`` (e.g. from a
    prior truncated write), a newline is prepended to ``payload`` so the
    next record starts on its own line and doesn't concatenate with the
    malformed last line.

    Raises:
        RuntimeError: Wrapping any ``OSError`` from the append or fsync, as
            in :func:`atomic_rewrite_jsonl` — ``except OSError`` around a
            call to this catches nothing.
    """
    try:
        # "a+b" rather than "ab" so the trailing-byte probe reuses this
        # handle instead of a second open(): Python seeks an append-mode
        # handle to EOF on open, so tell() is the size check, and O_APPEND
        # forces every write to EOF regardless of where the probe left the
        # read position.
        with target.open("a+b") as f:
            if f.tell() > 0:
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    f.write(b"\n")
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
    except OSError as e:
        msg = f"Failed to append to {target.name}: {e}"
        raise RuntimeError(msg) from e


_READ_CHUNK_SIZE = 1 << 20

# Per-line marks recorded by the classify pass and replayed by the two
# write passes. One byte per line, so the bookkeeping stays proportional to
# the line count rather than to the file's bytes.
_DROP = 0
_KEEP = 1
_ARCHIVE = 2


def _iter_lines(fh: IO[bytes]) -> Iterator[bytes]:
    r"""Yield lines from ``fh`` with ``bytes.splitlines(keepends=True)`` semantics.

    ``splitlines`` breaks on more separators than ``\n`` (``\r``, ``\v``,
    ``\f``, ``\x1c``-``\x1e``), so iterating the handle directly would
    partition a file differently than reading it whole. Not yielding the last element of
    each chunk until the next chunk is read keeps a separator that straddles a chunk
    boundary — ``\r`` then ``\n`` — from splitting into two lines.

    Peak memory is one chunk plus the longest line, not the whole file.
    """
    chunk_size = _READ_CHUNK_SIZE
    partial_line = b""
    while True:
        chunk = fh.read(chunk_size)
        if not chunk:
            break
        parts = (partial_line + chunk).splitlines(keepends=True)
        partial_line = parts.pop() if parts else b""
        yield from parts
    if partial_line:
        yield partial_line


def _copy_marked_lines(
    source: Path,
    marks: bytes,
    wanted: int,
    line_count: int,
) -> Callable[[IO[bytes]], int]:
    """Return a write_fn streaming ``source``'s ``wanted`` lines into a tempfile.

    ``marks`` pairs positionally with ``source``'s lines. ``strict=True`` on the zip
    means a source that changed between the classify pass and this one raises rather
    than writing a truncated file without an error.
    """

    def writer(f: IO[bytes]) -> int:
        with source.open("rb") as fh:
            for mark, raw_line in zip(marks, _iter_lines(fh), strict=True):
                if mark == wanted:
                    f.write(raw_line if raw_line.endswith(b"\n") else raw_line + b"\n")
        return line_count

    return writer


def split_and_rewrite_jsonl(
    source: Path,
    source_dir: Path,
    archive: Path,
    archive_dir: Path,
    classify: Callable[[bytes], bool],
    *,
    new_source_lines: Sequence[bytes] = (),
) -> tuple[int, int]:
    """Partition ``source`` into archive vs keep, then atomically rewrite both.

    ``classify(stripped_line)`` returns True when a line belongs in the archive
    file, False when it stays in the source file, and is called once per line.
    Blank lines are dropped on both sides. Lines that fail to be classified (e.g. a line
    that is not valid JSON whose classifier raises) are the caller's responsibility —
    they should classify such lines as "keep" so no line is dropped from the source
    without an error.

    ``new_source_lines``, each with its newline, are written after the lines that stay
    in the source, in the same rewrite, and are counted as remaining.

    The file is streamed three times — once to classify, once per output file
    to write — rather than held in memory as three copies. Callers already hold the
    store's advisory lock across the whole call, so the passes read one snapshot.

    Returns ``(archived_lines, remaining_lines)``. When nothing was classified
    as archive, the source is left untouched and ``(0, 0)`` is returned.
    """
    if not source.exists():
        return 0, 0

    marks = bytearray()
    archived_count = 0
    remaining_count = 0
    with source.open("rb") as fh:
        for raw_line in _iter_lines(fh):
            stripped = raw_line.strip()
            if not stripped:
                marks.append(_DROP)
            elif classify(stripped):
                marks.append(_ARCHIVE)
                archived_count += 1
            else:
                marks.append(_KEEP)
                remaining_count += 1

    if not archived_count:
        return 0, 0

    marks_bytes = bytes(marks)
    atomic_rewrite_jsonl(
        archive,
        archive_dir,
        _copy_marked_lines(source, marks_bytes, _ARCHIVE, archived_count),
    )
    copy_kept = _copy_marked_lines(source, marks_bytes, _KEEP, remaining_count)

    def _write_source(out: IO[bytes]) -> int:
        count = copy_kept(out)
        out.writelines(new_source_lines)
        return count + len(new_source_lines)

    atomic_rewrite_jsonl(source, source_dir, _write_source)

    return archived_count, remaining_count + len(new_source_lines)
