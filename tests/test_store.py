import pytest

from weltenbaum.harness.store import Episode, KnowledgeStore, Lesson

EPISODE = Episode("Do it.", "", [], solved=False, feedback="")


@pytest.fixture
def store(tmp_path):
    with KnowledgeStore(tmp_path / "knowledge.db") as opened:
        yield opened


def test_best_match_comes_first_and_the_limit_holds(store):
    lessons = [Lesson("python project", f"unrelated {n}") for n in "abc"]
    store.add(EPISODE, {}, [*lessons, Lesson("python project of Ferry Line 9", "weeks start late")])
    found = store.search("Which week? Python project, operator: Ferry Line 9", limit=2)
    assert len(found) == 2
    assert found[0].lesson == "weeks start late"


@pytest.mark.parametrize("text", ["", "a b", '"', "NEAR( * OR ^ : -- '", "nothing shared"])
def test_search_copes_with_any_text(store, text):
    store.add(EPISODE, {}, [Lesson("always", "test first")])
    assert store.search(text, limit=5) == []


def test_search_takes_a_whole_project_as_text(store):
    store.add(EPISODE, {}, [Lesson("always", "test word7")])
    assert len(store.search(" ".join(f"word{n}" for n in range(5000)), limit=5)) == 1


def test_a_note_is_confirmed_when_it_helps_and_blocked_when_it_keeps_misleading(store):
    store.add(EPISODE, {}, [Lesson("always", "test first")])
    assert store.search("test", 5)[0].status == "candidate"
    store.add(EPISODE, {1: "helped"}, [])
    assert store.search("test", 5)[0].status == "confirmed"
    store.add(EPISODE, {1: "misled"}, [])
    store.add(EPISODE, {1: None}, [])
    assert store.search("test", 5)[0].status == "confirmed"
    store.add(EPISODE, {1: "misled"}, [])
    assert store.search("test", 5) == []


def test_knowledge_survives_a_restart(tmp_path):
    with KnowledgeStore(tmp_path / "knowledge.db") as store:
        store.add(EPISODE, {}, [Lesson("always", "test first")])
    with KnowledgeStore(tmp_path / "knowledge.db") as store:
        assert store.search("test", 5)[0].lesson == "test first"
