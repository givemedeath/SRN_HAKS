"""Environment kit: buildings and props for the FRFZ areas. Nothing is generated on import."""
import contextlib
import shutil
from pathlib import Path

PROP_PACKS = ('srn_envprop', 'srn_envbuild')  # where envkit's placeables are: the first was full on 2026-12-30, and buildings go into the second since (user). The dark halo all share stays in the first


def require(condition, message):
    if not condition:
        raise ValueError(message)


def game_bytes(text, what):
    """`text` as the game reads its tables and set files (Windows-1252); a character that code page lacks is refused
    by name, so it is found before anything is written."""
    try:
        return text.encode('cp1252')
    except UnicodeEncodeError as error:
        raise ValueError(f'{what} has a character the game\'s code page lacks: {text[error.start:error.end]!r}') from None


@contextlib.contextmanager
def fresh(folder):
    """A folder that appears only when what fills it has finished. The work is done in `<folder>.partial`, which is
    moved into place at the end. A failure leaves the partial folder to be looked at, and the next attempt clears it:
    nothing half done passes for a finished result or stands in the way of the retry."""
    folder = Path(folder); staging = folder.with_name(folder.name + '.partial')
    require(not folder.exists(), 'A fresh folder is required: ' + str(folder))
    shutil.rmtree(staging, ignore_errors=True); staging.mkdir(parents=True)
    yield staging
    staging.rename(folder)
