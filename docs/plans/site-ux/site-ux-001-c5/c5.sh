#!/bin/bash
# site-ux-001 C.5: export all six site books on main and on the branch; normalise version + content hash.
set -u
export PATH=$HOME/.local/bin:$PATH
P=${P:-/tmp/py4kids-c5}
MAIN=/dev/shm/sux1-main; BR=${BR:?set BR to the branch checkout}; OUT=/dev/shm/sux1-c5
ROOT=${ROOT:-$(git rev-parse --show-toplevel)}; cd "$ROOT"
[ -d $MAIN ] || git worktree add --detach $MAIN main >/dev/null 2>&1
for d in aio-ml/reference/cache aio-dl/reference/cache; do [ -e $MAIN/$d ] || ln -s $ROOT/$d $MAIN/$d; done
mkdir -p $MAIN/build; [ -e $MAIN/build/aio-outputs ] || cp -r $ROOT/build/aio-outputs $MAIN/build/ 2>/dev/null
rm -rf "${OUT:?}"; mkdir -p $OUT
for side in main branch; do
  src=$([ $side = main ] && echo $MAIN || echo $BR)
  for b in python-projects python-concepts usaco-bronze acsl; do
    (cd $src && TMPDIR=/dev/shm uv run python -m tools.cli --root $src --book $b export --out $OUT/$side/$b) || echo "FAIL export $side $b"
  done
  for b in aio-ml aio-dl; do
    (cd $src && TMPDIR=/dev/shm uv run --group aio python -m tools.cli --root $src --book $b export --out $OUT/$side/$b) || echo "FAIL export $side $b"
  done
done
echo EXPORTS-DONE
