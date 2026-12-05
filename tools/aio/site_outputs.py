"""Export-time lesson outputs for the aio site export (design 014 D7; plan aio-003 Phase E).

`tools/aio/site_export.py` (plan aio-003 D.2) calls `notebook_outputs` for a lesson, overview or
review notebook that has a code cell without stored outputs. Phase E replaces this stub with the
cached nbclient executor (cache key, audit-hook recorder, `build/aio-outputs/<book>/`).
"""

from __future__ import annotations

from pathlib import Path


def notebook_outputs(repo_root: Path, book: str, notebook_path: Path) -> list[list[dict]]:
    """The outputs of every code cell of `notebook_path`, executed at export time.

    Returns one list per code cell, in cell order, each holding that cell's nbformat output dicts
    (`stream`, `execute_result`, `display_data`, `error`). The repo notebook is never written.
    """
    raise NotImplementedError(
        f"Phase E: export-time outputs for {Path(notebook_path).name} ({book}) are not implemented "
        "yet (tools/aio/site_outputs.py, plan aio-003 Phase E)")
