#!/usr/bin/env python3
"""Convert a VS Code/Jupyter percent-format .py file into a real .ipynb file.

This does not execute any cells. It only converts:

- `# %% [markdown]` into Markdown notebook cells
- `# %%` into code notebook cells
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Input percent-format Python file")
    parser.add_argument("output", help="Output .ipynb file")
    return parser.parse_args()


def with_notebook_newlines(lines: list[str]) -> list[str]:
    if not lines:
        return []
    return [line + "\n" for line in lines[:-1]] + [lines[-1]]


def main() -> int:
    args = parse_args()
    source = Path(args.source)
    output = Path(args.output)
    cells = []
    current = None

    def push_current() -> None:
        nonlocal current
        if current is None:
            return
        current["source"] = with_notebook_newlines(current["source"])
        cells.append(current)
        current = None

    for line in source.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped == "# %% [markdown]":
            push_current()
            current = {"cell_type": "markdown", "metadata": {}, "source": []}
            continue
        if stripped == "# %%":
            push_current()
            current = {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [],
            }
            continue

        if current is None:
            current = {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [],
            }

        if current["cell_type"] == "markdown":
            if line.startswith("# "):
                current["source"].append(line[2:])
            elif line.startswith("#"):
                current["source"].append(line[1:])
            else:
                current["source"].append(line)
        else:
            current["source"].append(line)

    push_current()
    notebook = {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    output.write_text(json.dumps(notebook, indent=2), encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
