"""Acceptance tests for the repo-store rename flow.

The store keeps repos under names. The repository owner asked for a rename
flow with three clauses:

1. renaming a repo changes the name it is found by,
2. the old name no longer resolves, and
3. renaming onto a name another repo already holds is refused.

The module under test (``deps_test.store``) is imported inside each test
body so that a missing implementation reads as a failing test rather than
a collection error.
"""

import pytest


def test_rename_changes_the_name_the_repo_is_found_by():
    from deps_test.store import RepoStore

    store = RepoStore()
    alpha = {"url": "https://example.test/alpha", "stars": 3}
    gamma = {"url": "https://example.test/gamma", "stars": 7}
    store.add("alpha", alpha)
    store.add("gamma", gamma)

    store.rename("alpha", "beta")

    # the renamed repo is now found by its new name, payload intact
    assert store.get("beta") == alpha
    # a repo that was not renamed is still found by its own name
    assert store.get("gamma") == gamma


def test_old_name_no_longer_resolves_after_rename():
    from deps_test.store import RepoStore

    store = RepoStore()
    payload = {"url": "https://example.test/docs", "private": True}
    store.add("docs", payload)

    store.rename("docs", "guides")
    with pytest.raises(KeyError):
        store.get("docs")

    # a second rename frees the intermediate name as well: only the
    # current name resolves, every previous name is gone
    store.rename("guides", "handbook")
    assert store.get("handbook") == payload
    with pytest.raises(KeyError):
        store.get("docs")
    with pytest.raises(KeyError):
        store.get("guides")


def test_rename_onto_a_name_another_repo_holds_is_refused():
    from deps_test.store import RepoStore

    store = RepoStore()
    left = {"url": "https://example.test/left"}
    right = {"url": "https://example.test/right"}
    store.add("left", left)
    store.add("right", right)

    with pytest.raises(ValueError):
        store.rename("left", "right")

    # refusal is atomic: the occupant keeps its name and payload, and the
    # repo that failed to move is still found by its old name
    assert store.get("right") == right
    assert store.get("left") == left

    # the refusal is about the target name being held, not about which
    # repo asked: renaming the other repo onto "left" is equally refused
    with pytest.raises(ValueError):
        store.rename("right", "left")
    assert store.get("right") == right
    assert store.get("left") == left


def test_rename_onto_a_freed_name_is_not_refused():
    from deps_test.store import RepoStore

    store = RepoStore()
    core = {"url": "https://example.test/core", "lang": "py"}
    web = {"url": "https://example.test/web", "lang": "js"}
    store.add("core", core)
    store.add("web", web)

    # once "core" moves away, its old name is no longer held by any repo,
    # so another repo may take it over
    store.rename("core", "plugins")
    store.rename("web", "core")

    assert store.get("core") == web
    assert store.get("plugins") == core
    with pytest.raises(KeyError):
        store.get("web")


def test_renaming_a_repo_that_does_not_exist_is_an_error():
    from deps_test.store import RepoStore

    store = RepoStore()
    real = {"url": "https://example.test/real"}
    store.add("real", real)

    with pytest.raises(KeyError):
        store.rename("ghost", "haunted")

    # the failed rename leaves the store untouched: no repo moved and no
    # new name was created
    assert store.get("real") == real
    with pytest.raises(KeyError):
        store.get("haunted")
