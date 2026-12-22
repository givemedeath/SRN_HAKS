"""Build an archive beside the one it replaces, so nothing is ever written into an existing file.

An archive under `output/` may be a hard link to a retired worktree's archive. nwn_erf writes into the file it is given,
which changed seven archived packs on 2026-12-22. `tools/Build-Haks.ps1` and `tools/Build-Tlk.ps1` do the same in PowerShell."""
import os
import shutil
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def replacing(target):
    """Give a path to build `target` at: a new folder beside it, under the same file name (nwn_erf takes the archive
    type from the name). When the block ends, the built file is renamed over `target`; read it back inside the block. A
    block that raises, or builds nothing, leaves `target` as it was."""
    target = Path(target)
    stage = target.parent / f'.building-{target.name}'
    if stage.exists():  # left by a build that was killed
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    try:
        yield stage / target.name
        os.replace(stage / target.name, target)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
