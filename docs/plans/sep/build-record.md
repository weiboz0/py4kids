# The build record and folder (sep-001)

`scripts/build-for-compare.sh` writes it, `tools/compare_builds.py` reads it.

```
OUT/build-record.json
OUT/content/<book>/…   OUT/ids/…                           stage "bundles"
OUT/content/<book>/…   OUT/site/…   OUT/runner/…           stage "sites"
```

| Field | Value |
|---|---|
| `format` | `1` |
| `stage` | `"bundles"` or `"sites"` |
| `code_commit`, `books_commit` | full SHAs (the same one while books and code share a repository) |
| `release_tag` | the tag given to the exporter |
| `target` | `"production"`, `"stand-in"` or `"local"` |
| `origins` | `{"site": …, "runner": …}` as `deploy/origins.mjs` resolves them |
| `books` | book ids in the order of `books.yaml` |
| `content_digest` | sha256 over `<path>\0<hex sha256>\n` of every file under `content/`, sorted by path |
| `release_id` | stage "sites" only |
| `notebook_runs` | stage "bundles" only: book id to the list of `site_outputs.RUNS` |

`ids/` is the whole of `site/ids/`: `<book>.json` for every book, and the `<book>-retired.yaml` files where they exist.
`notebook_runs` has every book, with an empty list where no notebook was asked for outputs.
Logs stay beside the folder, never in it.
