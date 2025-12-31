import pytest


@pytest.mark.modules
def test_modules_do_not_declare_multiple_versions_of_same_module(capabilities):
    lsa = capabilities.get("lsa", {})
    assert isinstance(lsa, dict)

    modules = lsa.get("modules")
    if modules is None:
        return

    assert isinstance(modules, list)
    assert all(isinstance(m, str) for m in modules)

    names: list[str] = []
    for module_id in modules:
        name = module_id.split(":", 1)[0]
        names.append(name)

    assert len(names) == len(set(names)), f"Duplicate module names in lsa.modules: {names!r}"

