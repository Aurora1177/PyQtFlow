# PyQtFlow

A self-contained **visual UI designer** for [PyQt6](https://www.riverbankcomputing.com/static/Docs/PyQt6/): design documents (JSON), canvas editing, property panel, and export to a single generated Python module.

- **Source / issues**: [https://github.com/Aurora1177/PyQtFlow](https://github.com/Aurora1177/PyQtFlow)
- **Python**: 3.9+
- **Required**: `PyQt6` (no WebEngine in the designer)

## Run (this monorepo)

From the repository that contains `src/qt_ui_builder/`:

```text
# Option A: from repo root
python main_designer.py
```

Or:

```text
# Option B: add src to module path, then run the package
cd src
python -m qt_ui_builder
```

## Run (standalone PyQtFlow repository)

The GitHub layout is expected to be:

```text
PyQtFlow/
  pyproject.toml          # from repository_root_pyproject.toml (see below)
  README.md
  LICENSE                 # optional
  qt_ui_builder/         # this directory (package)
    __init__.py
    __main__.py
    ...
```

From the **repository root** (the folder that contains `qt_ui_builder/`):

```text
python -m qt_ui_builder
```

Or, after an editable install:

```text
pip install -e .
pyqtflow
```

## Install dependencies

```text
pip install "PyQt6>=6.4"
```

For packaging, see `repository_root_pyproject.toml` in this folder: copy it to the **parent** of `qt_ui_builder/` and rename to `pyproject.toml`, and place a copy of this `README.md` at the same level (Git root).

## What it does

- **Document**: hierarchical widget tree, styles, and layout saved as JSON.
- **Canvas**: drag, resize, selection, and sync with the document.
- **Library**: built-in component presets; drag onto the canvas.
- **Code generation**: export the design to a single runnable PyQt6 Python file.

## Verify export (in the streaming_ocr monorepo only)

If you have `scripts/verify_qt_ui_builder_inspection_export.py` at the monorepo root:

```text
python scripts/verify_qt_ui_builder_inspection_export.py
```

## Publish to GitHub (PyQtFlow)

1. On GitHub, create the repository: [Aurora1177/PyQtFlow](https://github.com/Aurora1177/PyQtFlow) (empty, no README if you will push an existing tree).
2. On your machine, prepare a tree as in **Run (standalone)**.
3. From that tree:

```text
cd /path/to/PyQtFlow
git init
git add .
git commit -m "Initial import: PyQtFlow (qt_ui_builder)"
git branch -M main
git remote add origin https://github.com/Aurora1177/PyQtFlow.git
git push -u origin main
```

Use your preferred auth (SSH, `gh` CLI, or credential helper). The assistant environment cannot sign in to your GitHub account.

## License

Same as the parent project unless you set a different `LICENSE` in the PyQtFlow repository.
