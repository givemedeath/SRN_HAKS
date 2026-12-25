"""A store of an outfit build's slow stages, so a build repeats only what changed.

An outfit's build on one body spends its time in three places, a third each: cutting the parts to the body
(`tailor.shirt`, `tailor.trousers_and_shoes`), reading the shade each lies in (`tailor.occlusion`) and laying out and
painting each part's texture (`tailor.laid_part`). 385 s alone, measured 2026-12-23, of which Blender, the compiler and
the gates are under half a minute. Each of the three is a function of what it is given and of its own code, so its
result is kept under a key of both (`Store.memo`):

- what it is given, by value (`digest`): arrays by their bytes, settings by their text. Of a mapping or a loader it is
  given whole but reads in part (`Keyed`: a design's marks, the body's parts), only what it read counts, found out
  while it runs and kept with the result;
- its code (`code`): the function, and every function and constant of this repository it names, and those they name,
  read from the source files. A change elsewhere in the kit leaves the key alone: a gate mended, another garment
  added, and the parts they do not touch are not made again.

A result is never trusted on a guess: a value `digest` cannot read, or code that reads a file, is refused
(`Uncacheable`), not skipped; code that reaches for a name by its text is read with its whole module. `check` makes every stored result again and refuses one that
differs. A build's record says what was read from the store (`Store.used`). Outfits for publication and for a
baseline are built without a store: `python -m tools.tailorkit build ... --cache FOLDER` is for work in progress.

`python -m tools.tailorkit.cache FOLDER [--keep-gb N]` prunes a store to its newest `N` gigabytes.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
import pickle
import re
import struct
import symtable
import sys
import time
from collections.abc import Mapping
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
KEEP = 30 * 2 ** 30  # bytes a store is pruned to after a build that used it: an outfit on one body is about 0.3 GB
READS = re.compile(r'\b(open|read_text|read_bytes|write_text|write_bytes|iterdir|glob|rglob|subprocess|environ|getenv|load|loads|imread)\b')
# what a stage's code may not do unseen: read or write a file, run a program, read the environment
DYNAMIC = re.compile(r'\b(getattr|globals|locals|vars|eval|exec|__import__|importlib|__dict__)\b')  # a name reached by its text: its whole module is read


class Uncacheable(Exception):
    """A stage cannot be kept: a value that cannot be read, or code that cannot be followed."""


def digest(value):
    """The sha256 of `value` by what it holds: numbers, text, bytes, None, arrays (type, shape and bytes), and lists,
    tuples, sets and mappings of those. Anything else is refused (`Uncacheable`): an object's text is no measure of it."""
    out = hashlib.sha256()
    _feed(out, value)
    return out.hexdigest()


def _feed(out, value):
    if value is None or isinstance(value, (bool, np.bool_)):
        out.update(b'c' + repr(None if value is None else bool(value)).encode())
    elif isinstance(value, (int, np.integer)):
        out.update(b'i' + str(int(value)).encode() + b';')
    elif isinstance(value, (float, np.floating)):
        out.update(b'd' + struct.pack('<d', float(value)))
    elif isinstance(value, str):
        out.update(b's' + str(len(value.encode())).encode() + b':' + value.encode())
    elif isinstance(value, (bytes, bytearray)):
        out.update(b'b' + str(len(value)).encode() + b':' + bytes(value))
    elif isinstance(value, np.ndarray):
        if value.dtype.hasobject:
            raise Uncacheable('an array of objects')
        out.update(b'a' + value.dtype.str.encode() + repr(value.shape).encode())
        out.update(np.ascontiguousarray(value).tobytes())
    elif isinstance(value, (list, tuple)):
        out.update(b'l' if isinstance(value, list) else b't')
        out.update(str(len(value)).encode() + b':')
        for one in value:
            _feed(out, one)
    elif isinstance(value, (set, frozenset)):
        out.update(b'e' + ''.join(sorted(digest(one) for one in value)).encode())
    elif isinstance(value, Mapping):
        out.update(b'm' + ''.join(sorted(digest(key) + digest(one) for key, one in value.items())).encode())
    else:
        raise Uncacheable(f'a {type(value).__name__} is not read by value')


def file_digest(path):
    """The sha256 of a file's bytes: a tool a stage runs (the layout library) is given by this, not by its path."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


ALL = '*'  # what `Keyed` notes when it was read as a whole


class Keyed:
    """What a stage is given whole and reads in part: a mapping (`marks['shirt']`, `marks.get('glow')`, `'tie' in
    marks`) or a loader called with one name (`own('chest')`). `read` holds what was asked for, each with the digest of
    what was answered (`ABSENT` for a key that was not there); read whole (its keys, its length, iterated), `ALL`."""
    ABSENT = 'absent'

    def __init__(self, held):
        self._held, self.read = held, {}

    def _note(self, key, value, there=True):
        if not isinstance(key, str):
            raise Uncacheable(f'{key!r}: only what is asked for by name is followed')
        if key not in self.read:
            self.read[key] = digest(value) if there else Keyed.ABSENT

    def _whole(self):
        if not isinstance(self._held, Mapping):
            raise Uncacheable('a loader is not read whole')
        self.read[ALL] = digest(self._held)
        return self._held

    def __call__(self, key):
        value = self._held(key)
        self._note(key, value)
        return value

    def __getitem__(self, key):
        if key not in self._held:
            self._note(key, None, False)
        value = self._held[key]
        self._note(key, value)
        return value

    def get(self, key, default=None):
        there = key in self._held
        self._note(key, self._held[key] if there else None, there)
        return self._held[key] if there else default

    def __contains__(self, key):
        there = key in self._held
        self._note(key, self._held[key] if there else None, there)
        return there

    def __iter__(self):
        return iter(self._whole())

    def __len__(self):
        return len(self._whole())

    def keys(self):
        return self._whole().keys()

    def items(self):
        return self._whole().items()

    def values(self):
        return self._whole().values()

    def answers(self, read):
        """Whether what is held answers `read` (a kept result's) as it was answered then."""
        for key, was in read.items():
            if key == ALL:
                now = digest(self._held)
            elif isinstance(self._held, Mapping):
                now = digest(self._held[key]) if key in self._held else Keyed.ABSENT
            else:
                now = digest(self._held(key))
            if now != was:
                return False
        return True


class _Module:
    """One module's source, read once: its top-level statements by the names they bind, and what its imports name."""

    def __init__(self, name, path):
        self.name, self.path = name, Path(path)
        self.package = name if self.path.name == '__init__.py' else name.rpartition('.')[0]
        self.source = self.path.read_text(encoding='utf-8')
        self.tree = ast.parse(self.source)
        self.scopes = symtable.symtable(self.source, str(self.path), 'exec')
        self.binds, self.imports, self.loose = {}, {}, []  # name: [statements]; name: ('module', full) or ('name', module, name); [(statement, names)]
        self.all = list(self._flat(self.tree.body))
        for statement in self.all:
            self._read(statement)

    def _flat(self, body):
        for statement in body:
            if isinstance(statement, (ast.If, ast.Try, ast.With)):
                yield statement  # as a loose statement, for what it mentions
                for block in ('body', 'orelse', 'finalbody'):
                    yield from self._flat(getattr(statement, block, []))
                for handler in getattr(statement, 'handlers', []):
                    yield from self._flat(handler.body)
            else:
                yield statement

    def _read(self, statement):
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            self.binds.setdefault(statement.name, []).append(statement)
        elif isinstance(statement, (ast.Import, ast.ImportFrom)):
            self.imports.update(imported(statement, self.package))
        else:
            stored = {node.id for node in ast.walk(statement) if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del))}
            if isinstance(statement, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                for name in stored:
                    self.binds.setdefault(name, []).append(statement)
            self.loose.append((statement, {node.id for node in ast.walk(statement) if isinstance(node, ast.Name)}))

    def reaches(self, statement):
        """The names in `statement` that are the module's own, not the statement's: of a function or a class, what
        its scopes and theirs leave to the module (`symtable`), and what its decorators, defaults, annotations and
        bases name; of any other statement, every name in it."""
        if not isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return {node.id for node in ast.walk(statement) if isinstance(node, ast.Name)}
        tables = [table for table in self.scopes.get_children() if table.get_name() == statement.name
                  and statement.lineno - len(statement.decorator_list) - 1 <= table.get_lineno() <= statement.body[0].lineno]
        if len(tables) != 1:
            raise Uncacheable(f'{self.name}.{statement.name} (line {statement.lineno}): its scope was not found')
        names, waiting = set(), list(tables)
        while waiting:
            table = waiting.pop()
            names |= {symbol.get_name() for symbol in table.get_symbols() if symbol.is_global()}
            waiting += table.get_children()
        outer = list(statement.decorator_list)
        if isinstance(statement, ast.ClassDef):
            outer += statement.bases + [keyword.value for keyword in statement.keywords]
        for inner in ast.walk(statement):
            if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                given = inner.args
                outer += [one for one in given.defaults + given.kw_defaults if one is not None]
                outer += [one.annotation for one in given.posonlyargs + given.args + given.kwonlyargs + [given.vararg, given.kwarg] if one is not None and one.annotation is not None]
                outer += [inner.returns] if getattr(inner, 'returns', None) is not None else []
        return names | {node.id for one in outer for node in ast.walk(one) if isinstance(node, ast.Name)}

    def statements(self, name):
        """Every top-level statement that binds `name` or, not a function or a class, mentions it: what may have changed it."""
        found = list(self.binds.get(name, []))
        found += [statement for statement, names in self.loose if name in names and statement not in found]
        return found


def imported(statement, package):
    """{name: ('module', full name) or ('name', module, name)}: what an import statement binds, in `package`."""
    out = {}
    if isinstance(statement, ast.Import):
        for alias in statement.names:
            out[alias.asname or alias.name.split('.')[0]] = ('module', alias.name if alias.asname else alias.name.split('.')[0])
        return out
    base = importlib.util.resolve_name('.' * statement.level + (statement.module or ''), package) if statement.level else statement.module
    for alias in statement.names:
        if alias.name == '*':
            out['*' + base] = ('module', base)
            continue
        inner = f'{base}.{alias.name}'
        out[alias.asname or alias.name] = ('module', inner) if _path(inner) is not None else ('name', base, alias.name)
    return out


_PATHS, _MODULES = {}, {}


def forget():
    """Read every module's source anew: where a module's file was found and what it held are kept between calls."""
    _PATHS.clear()
    _MODULES.clear()


def _path(name):
    """The source file of the module `name`, or None: not found, or no Python source."""
    if name not in _PATHS:
        try:
            spec = importlib.util.find_spec(name)
        except (ImportError, ValueError, AttributeError):
            spec = None
        origin = getattr(spec, 'origin', None)
        _PATHS[name] = Path(origin) if origin and origin.endswith('.py') else None
    return _PATHS[name]


def _module(name, roots):
    """The module `name` read (`_Module`) if its source lies under one of `roots`, or None: another's code."""
    path = _path(name)
    if path is None or not any(root in path.resolve().parents for root in roots):
        return None
    key = (name, path.stat().st_mtime_ns)
    if key not in _MODULES:
        _MODULES[key] = _Module(name, path)
    return _MODULES[key]


def code(functions, roots=(REPO,), allowed=()):
    """(digest, names): the sha256 of the code the `functions` run, and what it was read from. Each function's own
    statement, and of every name of its module that names, every top-level statement that binds or mentions it, and so
    on through the modules under `roots`; a module of another's is given by its name and version. A statement is read
    as its syntax (`ast.dump`): a comment or a line's breaking changes nothing, a docstring does. Names are followed by
    syntax. A statement that reaches for a name by its text (`DYNAMIC`) brings its whole module, as a module handed
    on whole does. A statement that reads a file or runs a program (`READS`) is refused (`Uncacheable`): what it reads
    is no part of the source; but in the functions named in `allowed` (`module.name`), which the caller answers for."""
    roots = tuple(Path(root).resolve() for root in roots)
    seen, texts, outside, waiting = set(), {}, set(), []
    for function in functions:
        waiting.append((function.__module__, function.__qualname__.split('.')[0]))
    while waiting:
        at = waiting.pop()
        if at in seen:
            continue
        seen.add(at)
        module = _module(at[0], roots)
        if module is None:
            outside.add(at[0].split('.')[0])
            continue
        name = at[1]
        if name in module.imports and name not in module.binds:
            target = module.imports[name]
            waiting.append((target[1], None) if target[0] == 'module' else (target[1], target[2]))
            continue
        if name is None:  # a module handed on whole, or one that reaches for its own names by their text: all of it
            statements = [statement for statement in module.all if not isinstance(statement, (ast.Import, ast.ImportFrom))]
        else:
            statements = module.statements(name)
        if not statements:
            starred = [target[1] for key, target in module.imports.items() if key.startswith('*')]
            if starred:
                raise Uncacheable(f'{module.name}.{name}: from a starred import')
            continue  # a builtin, or a function's own name
        for statement in statements:
            texts[(module.name, name or ALL, statement.lineno)] = ast.dump(statement)
            words = _code_only(statement)
            if DYNAMIC.search(words):  # a name reached by its text may be any of its module's
                waiting.append((module.name, None))
            found = READS.search(words)
            if found and f'{module.name}.{name}' not in allowed and f'{module.name}.{getattr(statement, "name", name)}' not in allowed:
                raise Uncacheable(f'{module.name}.{getattr(statement, "name", name)} (line {statement.lineno}) reads or writes outside what it is given: {found.group(0)}')
            local = dict(module.imports)
            for node in ast.walk(statement):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    local.update(imported(node, module.package))
            reached = module.reaches(statement)
            brought = {key for node in ast.walk(statement) if isinstance(node, (ast.Import, ast.ImportFrom)) for key in imported(node, module.package)}
            parents = {id(child): node for node in ast.walk(statement) for child in ast.iter_child_nodes(node)}
            for node in ast.walk(statement):
                if not isinstance(node, ast.Name) or (node.id not in reached and node.id not in brought):
                    continue  # the statement's own: a parameter, a variable
                target = local.get(node.id)
                if target is None:
                    if node.id in module.binds:  # bound nowhere in the module: a builtin
                        waiting.append((module.name, node.id))
                    continue
                if target[0] == 'name':
                    waiting.append((target[1], target[2]))
                    continue
                at_module, up = target[1], parents.get(id(node))
                while isinstance(up, ast.Attribute):  # module.name, package.module.name
                    inner = f'{at_module}.{up.attr}'
                    if _path(inner) is None or up.attr in getattr(_module(at_module, roots), 'binds', {}):
                        waiting.append((at_module, up.attr))
                        break
                    at_module, node, up = inner, up, parents.get(id(up))
                else:
                    waiting.append((at_module, None))  # a module handed on whole
    out = hashlib.sha256()
    for key in sorted(texts):
        out.update(f'{key[0]} {key[1]}\n'.encode() + texts[key].encode() + b'\n')
    for name in sorted(outside):
        out.update(f'outside {name} {_version(name)}\n'.encode())
    out.update(f'python {sys.version_info[:3]}\n'.encode())
    return out.hexdigest(), sorted({f'{key[0]}.{key[1]}' for key in texts})


def _code_only(statement):
    """A statement's names and attributes as text, without its strings: a docstring that says `open` opens nothing."""
    words = []
    for node in ast.walk(statement):
        if isinstance(node, ast.Name):
            words.append(node.id)
        elif isinstance(node, ast.Attribute):
            words.append(node.attr)
    return ' '.join(words)


def _version(name):
    module = sys.modules.get(name)
    return getattr(module, '__version__', '') if module is not None else ''


class Store:
    """Results kept in `folder` by stage and key. `check`: a kept result is made again and refused if it differs.
    `used` counts, by stage, the results read from the store and the ones made."""

    def __init__(self, folder, check=False, roots=(REPO,), allowed=()):
        self.folder, self.check, self.roots, self.allowed = Path(folder), check, roots, tuple(allowed)
        self.used, self._codes = {}, {}

    def _code(self, function, also):
        key = (function, tuple(also))
        if key not in self._codes:
            self._codes[key] = code((function, *also), self.roots, self.allowed)[0]
        return self._codes[key]

    def memo(self, stage, function, given, keyed=None, tools=None, also=(), files=()):
        """`function(**given, **keyed, **tools)`, from the store if it was made before from the same. `given` is read by
        value whole; each of `keyed` (a mapping or a loader) by what the function reads of it (`Keyed`); `tools` are
        handed on unread, each answered for by one of `files` (a library it runs, by its bytes); `also` are functions
        its code is read with. The result is returned as the store holds it, made or read: what is done with it after is the same
        either way. What was given is refused changed (`Uncacheable`): a stage that writes into it is not kept."""
        keyed, tools = keyed or {}, tools or {}
        before = digest(given)
        base = hashlib.sha256('\n'.join([stage, self._code(function, also), before, *[file_digest(path) for path in files],
                                         ' '.join(sorted(keyed)), ' '.join(sorted(tools))]).encode()).hexdigest()
        folder = self.folder / stage / base[:2] / base
        count = self.used.setdefault(stage, {'read': 0, 'made': 0})
        wrapped = {name: Keyed(held) for name, held in keyed.items()}
        kept = None
        for manifest in sorted(folder.glob('*.json')) if folder.is_dir() else []:
            try:
                read = json.loads(manifest.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if all(wrapped[name].answers(read['read'].get(name, {})) for name in wrapped):
                kept = manifest
                break
        if kept is not None and not self.check:
            try:
                result = pickle.loads(kept.with_suffix('.pickle').read_bytes())
            except (OSError, pickle.UnpicklingError, EOFError):
                kept = None  # half written by a build that was stopped: made again
            else:
                try:
                    os.utime(kept)  # read now: pruned last
                except OSError:
                    pass  # pruned by another build since it was read: what was read stands
                count['read'] += 1
                return result
        result = function(**given, **wrapped, **tools)
        if digest(given) != before:
            raise Uncacheable(f'{stage}: {function.__name__} changed what it was given')
        packed = pickle.dumps(result, protocol=4)
        if kept is not None:  # `check`
            if hashlib.sha256(packed).digest() != hashlib.sha256(kept.with_suffix('.pickle').read_bytes()).digest():
                raise Uncacheable(f'{stage}: the kept result {kept} differs from the one made now')
            count['read'] += 1
            return pickle.loads(packed)
        read = {name: one.read for name, one in wrapped.items()}
        name = hashlib.sha256(json.dumps(read, sort_keys=True).encode()).hexdigest()[:16]
        folder.mkdir(parents=True, exist_ok=True)
        for suffix, data in (('.pickle', packed), ('.json', json.dumps({'stage': stage, 'function': function.__name__, 'read': read}, sort_keys=True).encode())):
            partial = folder / f'{name}{suffix}.{os.getpid()}.part'
            partial.write_bytes(data)
            try:
                os.replace(partial, folder / (name + suffix))  # the result first: a manifest names a whole one
            except OSError:  # another build made the same and holds it open to read: Windows refuses the move. What was made stands, kept or not
                partial.unlink(missing_ok=True)
                break
        count['made'] += 1
        return pickle.loads(packed)


def prune(folder, keep=KEEP):
    """Remove a store's results least lately read until it holds `keep` bytes at the most: (removed, bytes left).
    Other builds may be using the store: a file that is gone when it is reached was pruned by one of them, and one that
    cannot be removed is being read by one (Windows) and is left for the next prune. Neither stops this one: a build
    that had finished ended in a traceback, its result unsaid (review of PR 288, 2026-12-24)."""
    entries = []
    for packed in Path(folder).rglob('*.pickle'):
        manifest = packed.with_suffix('.json')
        try:
            entries.append((manifest.stat().st_mtime if manifest.is_file() else 0.0, packed.stat().st_size, packed, manifest))
        except OSError:
            continue
    total, removed = sum(entry[1] for entry in entries), 0
    for _, size, packed, manifest in sorted(entries, key=lambda entry: entry[0]):
        if total <= keep:
            break
        try:
            for path in (manifest, packed):  # the manifest first: no result is named that is gone
                path.unlink(missing_ok=True)
        except OSError:
            continue
        total, removed = total - size, removed + 1
    for partial in Path(folder).rglob('*.part'):
        try:
            if time.time() - partial.stat().st_mtime > 86400:
                partial.unlink()
        except OSError:
            continue  # a build's own, finished since it was listed
    return removed, total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('folder', type=Path)
    parser.add_argument('--keep-gb', type=float, default=KEEP / 2 ** 30)
    args = parser.parse_args(argv)
    removed, left = prune(args.folder, int(args.keep_gb * 2 ** 30))
    print(json.dumps({'removed': removed, 'gigabytes': round(left / 2 ** 30, 2)}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
