"""The verifier view: a copy of the working tree with no generator in it (design 018 D10).

Solution notebooks prove the authored answers, so nothing they run may reach the generators whose
answers they are compared with. For a book with variants, `tools.notebooks.exec_solutions_findings`
executes them here: a kernel, and any process a `verify` cell starts, finds no `variants/` directory
and no `variants.yaml` under a relative or repository-anchored path. The copy is the **working
tree**, so a local run checks the candidate files, not `HEAD`. Like the generators' audit hook, it
guards against accidental reuse; it is not a sandbox.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from .build import PACKAGE
from .spec import VARIANTS_FILE


def _view_files(root: Path) -> list[str]:
    """The tracked and the new unignored files that exist, without the variant sources."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others",
                             "--exclude-standard"], capture_output=True, check=False)
    if listed.returncode != 0:
        raise ValueError(f"{root}: git ls-files failed: {listed.stderr.decode().strip()}")
    names = {name for name in listed.stdout.decode("utf-8").split("\0") if name}
    return sorted(name for name in names
                  if (root / name).is_file() and PurePosixPath(name).name != VARIANTS_FILE
                  and PACKAGE not in PurePosixPath(name).parts[:-1])


@contextmanager
def verifier_view(root: Path) -> Iterator[Path]:
    """The temporary copy's root, removed on exit."""
    root = Path(root)
    with tempfile.TemporaryDirectory(prefix="py4kids-verifier-") as temp:
        view = Path(temp) / "tree"
        for name in _view_files(root):
            target = view / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / name, target)
        yield view
