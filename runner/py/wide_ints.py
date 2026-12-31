"""64-bit counts and positions on the browser's 32-bit Python (plan aio-006, ruling of 2026-12-30).

NumPy counts and indexes with the machine's own integers, and in the browser these have 32 bits. An
``int64`` array, which is what ``rng.integers`` and pandas give, is then refused by a few functions with
"Cannot cast array data from dtype('int64') to dtype('int32') according to the rule 'safe'". The same
code is right on a student's own computer, so ``install`` makes ``np.bincount``, ``np.repeat``, ``np.take``,
``np.choose`` and ``np.put`` do here what they do there:

- NumPy's own function is called first, with the arguments as they are. Only that one error leads
  further, or a number that does not fit ("Python int too large to convert to C long"), so every other call,
  result and error is NumPy's. One case is looked at before: of a single ``np.int64`` or ``np.uint64`` beyond 32 bits NumPy
  2.0 silently takes the lower half here, and ``np.take(x, np.int64(2**40))`` would be ``x[0]``.
- Then the counts or positions are cast, when each fits. For one that does not, the error is the one of a
  64-bit machine: an index out of bounds, or more memory than there is.

``harness.prepare`` installs them, before it records the clean process, in a worker with packages; a
Python book's worker never loads this module. Array methods and ``np.add.reduceat`` cannot be replaced
like that: there ``hint`` adds a line to the one error.
"""

from __future__ import annotations

import functools
import re

import numpy as np

_REFUSED = re.compile(r"Cannot cast (?:array data|scalar) from dtype\('(?:int64|uint32)'\) to dtype\('int32'\) "
                      r"according to the rule 'safe'")
_TOO_LARGE = "Python int too large to convert to C long"
HINT = ("The browser's Python counts with 32-bit numbers, and yours have 64: "
        "write .astype(int) after the counts or positions.")
LOW, HIGH = -(2**31), 2**31 - 1


def refused(text: str) -> bool:
    return _REFUSED.search(text) is not None


def hint(exc: BaseException) -> str:
    """The line that the one error gets after its traceback, or nothing."""
    return f"{HINT}\n" if isinstance(exc, TypeError) and refused(str(exc)) else ""


def _fits(values) -> bool:
    return not values.size or (int(values.min()) >= LOW and int(values.max()) <= HIGH)


def _no_memory(shape: tuple, dtype) -> Exception:
    return np._core._exceptions._ArrayMemoryError(shape, np.dtype(dtype))


def _argument(args: tuple, kwargs: dict, at: int, name: str, default=None):
    return args[at] if len(args) > at else kwargs.get(name, default)


def _mode(value) -> str:
    """``raise``, ``wrap`` or ``clip``, however NumPy lets it be written."""
    return {0: "clip", 1: "wrap", 2: "raise"}.get(value) or {
        "c": "clip", "w": "wrap"}.get(str(value)[:1].lower(), "raise")


def _positions(values, size: int, mode: str):
    """``values`` within 32 bits: those that are out of bounds stay so, on the same side."""
    if mode == "wrap" and size:
        return np.mod(values, size).astype(np.intp)
    return np.clip(values, -size - 1, size).astype(np.intp)


def _indexed(call, values, size, mode):
    """``call`` with ``values`` as positions along ``size()`` items; an error names the student's own index."""
    if _fits(values):
        return call(values.astype(np.intp))
    try:
        size = size()
    except (IndexError, TypeError):  # an axis that is not there, say: NumPy tells
        size = 0
    narrow = np.asarray(_positions(values, size, _mode(mode)))
    try:
        return call(narrow)
    except np.exceptions.AxisError:  # an IndexError too, but not about a position
        raise
    except IndexError as exc:
        outside = np.asarray((values < -size) | (values >= size))
        if not outside.any():
            raise
        text = str(exc).replace(f"index {narrow[outside].flat[0]} ", f"index {values[outside].flat[0]} ")
    raise IndexError(text)


def _bincount(call, values, args, kwargs):
    if _fits(values) or int(values.min()) < 0:
        return call(np.clip(values, -1, HIGH).astype(np.intp))
    call(np.zeros_like(values, dtype=np.intp))  # what is wrong with the other arguments comes first
    weights = _argument(args, kwargs, 1, "weights")
    raise _no_memory((int(values.max()) + 1,), "int64" if weights is None else "float64")


def _repeat(call, values, args, kwargs):
    array = np.asarray(_argument(args, kwargs, 0, "a"))
    axis = _argument(args, kwargs, 2, "axis")
    if values.size and int(values.min()) < 0:
        return call(np.clip(values, -1, HIGH).astype(np.intp))
    length = array.size if axis is None else array.shape[axis] if -array.ndim <= axis < array.ndim else 0
    total = sum(map(int, values.ravel())) * (length if values.size == 1 else 1)
    if total <= HIGH:
        return call(np.minimum(values, HIGH).astype(np.intp))  # above it only where nothing is repeated
    call(np.zeros_like(values, dtype=np.intp))
    shape = [total] if axis is None else [*array.shape]
    if axis is not None:
        shape[axis] = total
    raise _no_memory(tuple(shape), array.dtype)


def _take(call, values, args, kwargs):
    array, axis = _argument(args, kwargs, 0, "a"), _argument(args, kwargs, 2, "axis")
    return _indexed(call, values, lambda: np.size(array) if axis is None else np.shape(array)[axis],
                    _argument(args, kwargs, 4, "mode", "raise"))


def _put(call, values, args, kwargs):
    return _indexed(call, values, lambda: np.size(_argument(args, kwargs, 0, "a")),
                    _argument(args, kwargs, 3, "mode", "raise"))


def _choose(call, values, args, kwargs):
    return _indexed(call, values, lambda: len(_argument(args, kwargs, 1, "choices")),
                    _argument(args, kwargs, 3, "mode", "raise"))


#: Function -> where its counts or positions stand, their name, and what to do with them.
_FUNCTIONS = {
    "bincount": (0, "x", _bincount),
    "repeat": (1, "repeats", _repeat),
    "take": (1, "indices", _take),
    "choose": (0, "a", _choose),
    "put": (1, "ind", _put),
}


def _wide(function, at: int, name: str, narrowed):
    @functools.wraps(function)
    def wide(*args, **kwargs):
        given = _argument(args, kwargs, at, name)
        if not (isinstance(given, np.integer) and not LOW <= int(given) <= HIGH):
            try:
                return function(*args, **kwargs)
            except (TypeError, OverflowError) as exc:
                if not (refused(str(exc)) or str(exc) == _TOO_LARGE):
                    raise
                error = exc
            error.__traceback__ = None
        values = np.asarray(given)
        if values.dtype.kind not in "iu":  # another argument was refused, or a number beyond 64 bits
            raise error

        if values.dtype == np.uint64:
            if name in ("a", "x"):  # np.choose and np.bincount refuse it everywhere
                return function(*args, **kwargs)
            values = values.astype(np.int64)  # as NumPy reads a single one on a 64-bit machine

        def call(narrow):
            if len(args) > at:
                return function(*args[:at], narrow, *args[at + 1 :], **kwargs)
            return function(*args, **{**kwargs, name: narrow})

        return narrowed(call, values, args, kwargs)

    return wide


def install() -> None:
    """Replace the five functions, on a machine whose own integers have 32 bits, once."""
    if np.iinfo(np.intp).bits != 32:
        return
    for name, (at, argument, narrowed) in _FUNCTIONS.items():
        function = getattr(np, name)
        if getattr(function, "__code__", None) is None or function.__code__.co_filename != __file__:
            setattr(np, name, _wide(function, at, argument, narrowed))


def without_frames(exc: BaseException) -> None:
    """Take this module's frames out of an exception's traceback, and out of those behind it."""
    seen: set[int] = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        kept = []
        frame = exc.__traceback__
        while frame is not None:
            if frame.tb_frame.f_code.co_filename != __file__:
                kept.append(frame)
            frame = frame.tb_next
        for one, after in zip(kept, [*kept[1:], None]):
            one.tb_next = after
        exc.__traceback__ = kept[0] if kept else None
        exc = exc.__cause__ or exc.__context__
