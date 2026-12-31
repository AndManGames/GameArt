# Contributing to GameArt

Small, focused contributions are welcome. Use English for issues, pull requests, code and documentation. Follow the [code of conduct](CODE_OF_CONDUCT.md).

## Pick one change

- **No code:** [report a bug](https://github.com/AndManGames/GameArt/issues/new?template=bug.yml) or [pitch a style](https://github.com/AndManGames/GameArt/issues/new?template=feature.yml). For a print problem, specify the size, edition, DPI, wrap and what you saw on paper.
- **First PR:** check open issues and PRs. Comment before starting to avoid duplicate work. Discuss large changes, new dependencies or capture methods first.
- **Privacy:** use synthetic coordinates, the built-in demo and temporary paths. Do not post real CSVs, personal screenshots, logs or credentials. Keep capture explicit, local and stoppable. Tests must never read a real mouse.

## Run locally

Fork and clone the repository. Create a topic branch from up-to-date `main`, e.g. `git switch -c fix/canvas-corners`. With Python 3.14:

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -e ".[dev]"
pre-commit install
python -m pytest -q
pre-commit run --all-files
python -m build
```

Run `ruff format .` for formatting and `ruff check .` for lint. Keep the environment active for local hooks. For documentation-only changes, preview the Markdown and check the links. CI still runs the full suite.

## Where changes belong

| Area | Start here | Check |
| --- | --- | --- |
| Recording and CSV | `src/gameart/inputs/`, `session.py` | `tests/test_session.py` |
| Layout, brushes, palettes | `src/gameart/draw/geometry.py`, `draw/art.py` | `tests/test_prints.py` |
| Dimensions, wrap, PNG | `src/gameart/printing.py` | `tests/test_prints.py` |
| Desktop, CLI and API | `src/gameart/gui.py`, `cli.py`, `api.py` | `tests/test_studio.py`, `tests/test_prints.py` |

Reproduce bugs with a failing test. For a renderer change compare the same synthetic demo before and after at preview size and at 100% print zoom, plus a long session. Include a small comparison, not full-resolution prints. Regenerate the README artwork with `python tools/gallery.py` only for intentional gallery updates. Avoid pixel hashes tied to one OS or library build.

## Submit and review

Push to your fork and open a PR against `AndManGames/GameArt:main`. Link the issue (`Closes #123`), describe player impact, checks and anything unverified. Keep unrelated refactors, generated distributions and version bumps out. Push review fixes to the same branch.

A maintainer may need to approve CI from forks. **Verify GameArt** collects lint, packaging and synthetic tests across Windows and Linux. The maintainer reviews external contributions, resolves scope and merges after checks pass and conversations are resolved. Merging does not publish a release. See [repository and release policy](docs/maintainers.md).

AI assistance is welcome. Review every line, be able to explain it and credit third-party sources and licenses. Submit only material you can contribute under the [MIT license](LICENSE). Report vulnerabilities [privately](SECURITY.md).
