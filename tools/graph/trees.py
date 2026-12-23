"""Where a brick's files come from: a working tree, or a git revision read without checking it out."""

from __future__ import annotations

import subprocess
from pathlib import Path

from public_imports import SKIP_DIRS  # GR1: the same folders are never read

from .facts import blob_id

READ_SUFFIXES = (".py", ".ipynb")
MAX_HASHED_BYTES = 5_000_000
"""A larger working-tree data file (an image, a model) is identified by its size, not read;
``.py`` and ``.ipynb`` files are always hashed, whatever their size."""


def _skipped(path: str) -> bool:
    return any(part in SKIP_DIRS for part in path.split("/")[:-1])


def merge_base(repo: Path, base: str, head: str) -> str:
    """The commit ``head`` left ``base`` at: ``base`` itself when it is an ancestor of ``head``."""
    done = subprocess.run(["git", "-C", str(repo), "merge-base", base, head], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{repo}: no merge base of {base!r} and {head!r}. {done.stderr.strip()}".strip())
    return done.stdout.strip()


def head_revision(folder: Path) -> str:
    """The commit checked out in ``folder``; empty when it is not the top of a git checkout."""
    done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-prefix", "HEAD"], capture_output=True,
                          text=True)
    prefix, _, revision = done.stdout.partition("\n")
    return revision.strip() if done.returncode == 0 and not prefix else ""


class WorkTree:
    """The files of a folder as they are on disk."""

    def __init__(self, root: Path) -> None:
        self.root = self.folder = root.resolve()
        self.name = self.root.name
        self.label = "working tree"
        self.rev = head_revision(self.root)

    def files(self) -> dict[str, str]:
        """Relative POSIX path -> git blob id, for every file."""
        out: dict[str, str] = {}
        for path in sorted(self.root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(self.root).as_posix()
            if rel.startswith(".git/") or _skipped(rel):
                continue
            size = path.stat().st_size
            if rel.endswith(READ_SUFFIXES) or size <= MAX_HASHED_BYTES:  # code is always hashed
                out[rel] = blob_id(path.read_bytes())
            else:
                out[rel] = f"size:{size}"
        return out

    def read(self, rel: str, blob: str = "") -> bytes:
        """The bytes of a file listed as ``blob``; stops when they are others by now, since what is read from
        them would be kept under the old id."""
        try:
            data = (self.root / rel).read_bytes()
        except OSError as exc:
            raise SystemExit(f"{self.root / rel}: cannot be read ({exc.strerror}); run it again") from exc
        if blob and not blob.startswith("size:") and blob_id(data) != blob:
            raise SystemExit(f"{self.root / rel}: edited while the folder was read; run it again")
        return data

    def prefetch(self, blobs: list[str]) -> None:
        return None


class GitTree:
    """The files of one revision of a git repository (``git ls-tree``; blobs read by id).

    In a partial (blob-less) clone the blobs that are needed and missing are fetched in batches
    first, instead of one lazy fetch per file. **This writes to the brick's own ``.git``**: the
    fetched blobs are stored in its object database (``git fetch origin <blob ids>``, no ref and no
    working-tree file changes), exactly as git's own lazy fetch would.
    """

    def __init__(self, repo: Path, rev: str, name: str | None = None) -> None:
        self.repo = self.folder = repo.resolve()
        self.rev = self._git("rev-parse", f"{rev}^{{commit}}").strip()
        self.name = name or self.repo.name
        self.label = self.rev[:12]
        self._batch: subprocess.Popen | None = None

    def _git(self, *args: str, data: bytes | None = None) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], input=data, check=True,
                              capture_output=True).stdout.decode("utf-8", "replace")

    def files(self) -> dict[str, str]:
        out: dict[str, str] = {}
        listing = subprocess.run(["git", "-C", str(self.repo), "ls-tree", "-r", "-z", self.rev],
                                 check=True, capture_output=True).stdout
        for entry in listing.split(b"\0"):
            if not entry:
                continue
            meta, _, path = entry.partition(b"\t")
            mode, kind, sha = meta.split()
            rel = path.decode("utf-8", "replace")
            if kind != b"blob" or _skipped(rel):
                continue
            out[rel] = sha.decode()
        return out

    def prefetch(self, blobs: list[str]) -> None:
        if not blobs:
            return
        missing = {line[1:] for line in self._git(
            "rev-list", "--objects", "--missing=print", "--no-object-names",
            f"{self.rev}^{{tree}}").splitlines() if line.startswith("?")}
        wanted = sorted(set(blobs) & missing)
        for i in range(0, len(wanted), 400):
            try:
                self._git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags",
                          "--no-write-fetch-head", "--filter=blob:none", "origin", *wanted[i:i + 400])
            except subprocess.CalledProcessError:
                return  # the lazy fetch of ``read`` still works, one blob at a time

    def read(self, rel: str, blob: str = "") -> bytes:
        if self._batch is None:
            self._batch = subprocess.Popen(["git", "-C", str(self.repo), "cat-file", "--batch"],
                                           stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        assert self._batch.stdin and self._batch.stdout
        self._batch.stdin.write(((blob or f"{self.rev}:{rel}") + "\n").encode())
        self._batch.stdin.flush()
        header = self._batch.stdout.readline().split()
        if len(header) < 3 or header[1] == b"missing":
            raise SystemExit(f"{self.repo}: git cannot read {rel} at {self.label}; fetch the missing objects first")
        size = int(header[2])
        data = self._batch.stdout.read(size)
        self._batch.stdout.read(1)
        return data

    def close(self) -> None:
        if self._batch is not None:
            self._batch.stdin.close()  # type: ignore[union-attr]
            self._batch.wait()
            self._batch = None

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass
