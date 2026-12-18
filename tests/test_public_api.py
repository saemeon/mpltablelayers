"""Smoke test of the public interface: every name in `__all__` imports."""

import importlib

import pytest

import mpltablelayers


def test_all_has_no_duplicates():
    seen = set()
    duplicates = {n for n in mpltablelayers.__all__ if n in seen or seen.add(n)}
    assert not duplicates


@pytest.mark.parametrize("name", mpltablelayers.__all__)
def test_name_resolves(name):
    module = importlib.import_module("mpltablelayers")
    assert getattr(module, name, None) is not None


def test_star_import_gives_all():
    namespace = {}
    exec("from mpltablelayers import *", namespace)
    missing = set(mpltablelayers.__all__) - set(namespace)
    assert not missing


def test_table_is_the_function():
    # The function `table` shadows the internal module of the same name.
    assert callable(mpltablelayers.table)
    assert not isinstance(mpltablelayers.table, type(mpltablelayers))
