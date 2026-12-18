"""Smoke test of the public interface: every name in `__all__` imports."""

import importlib
import importlib.metadata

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


# A public function whose first parameter is a selection or a table has a method
# of the same name on `Selection` or `Table` (devdocs/architecture.md).
METHOD_OWNERS = {
    "selection": "Selection",
    "sel": "Selection",
    "table": "Table",
    "t": "Table",
}
# selection_transform(sel) is the property `Selection.transform`.
NO_METHOD = {"selection_transform"}


def _functions_with_owner():
    import inspect

    for name in mpltablelayers.__all__:
        obj = getattr(mpltablelayers, name)
        if not inspect.isfunction(obj) or name in NO_METHOD:
            continue
        params = list(inspect.signature(obj).parameters)
        if params and params[0] in METHOD_OWNERS:
            yield name, METHOD_OWNERS[params[0]]


@pytest.mark.parametrize(("name", "owner"), list(_functions_with_owner()))
def test_function_has_a_method(name, owner):
    assert callable(getattr(getattr(mpltablelayers, owner), name, None))


def test_the_styler_extra_installs_jinja2():
    # pandas' DataFrame.style needs jinja2; the extra names it for users
    requires = importlib.metadata.requires("mpltablelayers") or []
    assert 'jinja2; extra == "styler"' in requires
