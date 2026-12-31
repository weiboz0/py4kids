"""Undoing what one run leaves behind in the process, for the worker that serves several
(design 019 D11, plan aio-005 Phase B).

A package item's cases, and its Runs, share one worker. ``ProcessState(modules)`` records the
process as the worker booted it; ``restore()`` puts it back before each case or Run:

- the top-level attributes of the runner's own grading modules (those of their classes too), of
  ``modules``' packages, their direct submodules, ``builtins``,
  ``math`` and ``random``, and what is in those that are lists, dicts or sets (``numpy.__all__``),
  put back into the same objects;
- modules loaded from a run's own folder, and ``sys.modules`` entries a program replaced;
- ``os.environ``, ``sys.path``, the recursion limit and the warning filters;
- numpy's error state and print options, pandas' and scikit-learn's options, matplotlib's
  ``rcParams`` and open figures;
- ``random`` and ``numpy.random`` are reseeded (a case then seeds both with its number).

A patch deeper inside a library (a method of ``DataFrame``) is not undone. Nor is one of an attribute of
a library's module that was loaded after the snapshot (``scipy.signal``, say, by a program's own import):
only what was there is recorded. Reloading the page, or any fresh worker, clears both.
"""

from __future__ import annotations

import builtins
import math
import operator
import os
import random
import sys
import types
import warnings
from collections.abc import Container

_MISSING = object()
#: The runner's own modules that grade a check: a program that imports one and changes it does so for its
#: own check only. (``harness`` is left out: it keeps the worker's state in its names.)
_OWN = ("case_norm", "case_program", "program_runs", "wide_ints")


def _copy(value):
    return list(value) if type(value) is list else value


class _Contents:
    """What the public lists, dicts and sets among modules' attributes hold, and those inside them.

    A name starting with an underscore is a library's own: its caches and registries grow as
    submodules load, and those stay loaded. ``__all__`` is what ``import *`` reads.
    """

    def __init__(self, attributes: list[tuple[object, dict]]):
        self.saved: dict[int, tuple[object, object]] = {}
        for _module, saved in attributes:
            for name, value in saved.items():
                if name == "__all__" or not name.startswith("_"):
                    self._save(value)

    def _save(self, value) -> None:
        if type(value) not in (list, dict, set) or id(value) in self.saved:
            return
        held = value.copy()
        self.saved[id(value)] = (value, held)
        for inner in held.values() if type(value) is dict else held if type(value) is list else ():
            self._save(inner)

    def restore(self) -> None:
        for value, held in self.saved.values():
            if type(value) is dict:
                same = len(value) == len(held) and all(
                    a is c and b is d for (a, b), (c, d) in zip(value.items(), held.items())
                )
            elif type(value) is list:
                same = len(value) == len(held) and all(map(operator.is_, value, held))
            else:
                same = value == held
            if same:
                continue
            value.clear()
            if type(value) is list:
                value.extend(held)
            else:
                value.update(held)


def _is_under(module, root: str) -> bool:
    """Was ``module`` loaded from a folder in ``root``?"""
    try:
        paths = [module.__file__] if getattr(module, "__file__", None) else list(getattr(module, "__path__", ()))
        return any(str(path).startswith(root + os.sep) for path in paths)
    except Exception:  # noqa: BLE001 - a program may put any object in sys.modules
        return False


class ProcessState:
    def __init__(self, modules: list[str]):
        packages = self.packages = {name.partition(".")[0] for name in modules}
        self.modules = dict(sys.modules)
        watched = [builtins, math, random, *(self.modules[name] for name in _OWN if name in self.modules)] + [
            module
            for name, module in self.modules.items()
            if name.partition(".")[0] in packages and name.count(".") <= 1 and isinstance(module, types.ModuleType)
        ]
        self.attributes = [(module, dict(vars(module))) for module in watched]
        self.classes = [
            (cls, dict(vars(cls)))
            for name in _OWN if name in self.modules
            for cls in vars(self.modules[name]).values() if isinstance(cls, type) and cls.__module__ == name
        ]
        self.contents = _Contents(self.attributes)
        self.environ = dict(os.environ)
        self.path_list, self.path = sys.path, list(sys.path)
        self.recursion_limit = sys.getrecursionlimit()
        self.filters, self.showwarning = list(warnings.filters), warnings.showwarning
        self.library_state = [
            state()
            for name, state in (
                ("numpy", _numpy),
                ("pandas", _pandas),
                ("sklearn", _sklearn),
                ("matplotlib", _matplotlib),
            )
            if name in packages
        ]

    def restore(self, root: str) -> None:
        """Put the process back; ``root`` is the folder the runs' own folders are in."""
        for module, saved in self.attributes:
            _restore_attributes(module, saved, self.modules)
        for cls, saved in self.classes:
            _restore_class(cls, saved)
        self.contents.restore()
        self._restore_modules(root)
        # A library's modules loaded since are clean ones for the next run.
        self.modules.update((name, module) for name, module in sys.modules.items()
                            if name not in self.modules and name.partition(".")[0] in self.packages)
        if dict(os.environ) != self.environ:
            os.environ.clear()
            os.environ.update(self.environ)
        self.path_list[:] = self.path
        sys.path = self.path_list
        for path in [p for p in sys.path_importer_cache if p.startswith(root + os.sep)]:
            del sys.path_importer_cache[path]
        sys.setrecursionlimit(self.recursion_limit)
        warnings.filters[:] = self.filters
        warnings.showwarning = self.showwarning
        # Also forgets which "once per place" warnings were already shown.
        warnings._filters_mutated()
        random.seed()
        for restore in self.library_state:
            restore()

    def _restore_modules(self, root: str) -> None:
        for name, module in list(sys.modules.items()):
            if name not in self.modules and (name == "turtle" or _is_under(module, root)):
                del sys.modules[name]
        for name, module in self.modules.items():
            if sys.modules.get(name) is not module:
                sys.modules[name] = module


def _from_library(module: types.ModuleType, value: object, loaded: Container[str]) -> bool:
    """Whether a new name of `module` came with a module of its library that is not among the `loaded` ones of
    a snapshot, and stays: that module itself, or what loading it adds to another (`sklearn.experimental`
    does), since a second import would not add it again."""
    home = value.__name__ if isinstance(value, types.ModuleType) else getattr(value, "__module__", None)
    package = module.__name__.partition(".")[0]
    return isinstance(home, str) and home.partition(".")[0] == package and (
        home in sys.modules and home not in loaded)


def _restore_attributes(module, saved: dict, loaded: Container[str]) -> None:
    now = vars(module)
    for name in [name for name in now if name not in saved]:
        if _from_library(module, now[name], loaded):
            saved[name] = now[name]  # from now on part of the clean process, as its module is
        else:
            del now[name]
    for name, value in saved.items():
        if now.get(name, _MISSING) is not value:
            now[name] = value


def _restore_class(cls: type, saved: dict) -> None:
    for name in [name for name in vars(cls) if name not in saved]:
        type.__delattr__(cls, name)
    for name, value in saved.items():
        if vars(cls).get(name, _MISSING) is not value:
            type.__setattr__(cls, name, value)


def _numpy():
    import numpy

    errors, call, options = numpy.geterr(), numpy.geterrcall(), numpy.get_printoptions()

    def restore():
        numpy.seterr(**errors)
        numpy.seterrcall(call)
        numpy.set_printoptions(**options)
        numpy.random.seed()

    return restore


def _pandas():
    from pandas._config import config

    saved = {key: config._get_option(key, silent=True) for key in config._registered_options}

    def restore():
        for key, value in saved.items():
            now = config._get_option(key, silent=True)
            if now is not value and now != value:
                config._set_option(key, value, silent=True)

    return restore


def _sklearn():
    import sklearn

    saved = sklearn.get_config()
    return lambda: sklearn.set_config(**saved)


def _matplotlib():
    import matplotlib
    from matplotlib import pyplot

    rc = matplotlib.rcParams
    # As a plain dict: its own accessors validate, and warn about deprecated keys.
    saved = {key: _copy(dict.__getitem__(rc, key)) for key in dict.keys(rc)}

    def restore():
        pyplot.close("all")
        dict.clear(rc)
        dict.update(rc, {key: _copy(value) for key, value in saved.items()})

    return restore
