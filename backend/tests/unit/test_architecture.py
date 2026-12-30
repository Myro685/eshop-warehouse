"""Závislosti mezi vrstvami vedou jen jedním směrem. Pravidla jsou v pyproject.toml."""

from importlinter.cli import lint_imports


def test_layers_depend_only_downwards():
    assert lint_imports(no_cache=True) == 0
