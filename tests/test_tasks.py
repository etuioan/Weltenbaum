import ast
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import weltenbaum.harness
from weltenbaum.benchmark.tasks import load_tasks

TASKS = load_tasks(Path(__file__).parents[1] / "tasks" / "dev")


def test_every_project_has_two_contexts_with_opposing_rules():
    assert len(TASKS) == 20
    rules: dict[str, dict[str, str]] = {}
    for task in TASKS:
        if task.rule:
            rules.setdefault(task.project, {})[task.context] = task.rule
    assert len(rules) == 3
    assert all(len(contexts) == 2 and len(set(contexts.values())) == 2 for contexts in rules.values())


def test_house_rule_is_not_given_away():
    for task in TASKS:
        if task.rule:
            visible = task.statement + "".join(content.decode() for content in task.files.values())
            for hint in (task.rule, "round", "Saturday", "Sunday", "upper case", "lower case", "underscore"):
                assert hint not in visible, task.id


def test_no_word_gives_away_the_context():
    """Tasks of one context only share words that the project's other context has too."""
    words: dict[str, dict[str, list[set[str]]]] = defaultdict(lambda: defaultdict(list))
    for task in TASKS:
        text = b"\n".join(task.files.values()).decode().casefold()
        words[task.project][task.context].append(set(re.findall(r"\w+", text)))
    for contexts in words.values():
        for context, tasks in contexts.items():
            elsewhere = set().union(*(w for other in contexts if other != context for w in contexts[other]))
            for first, second in combinations(tasks, 2):
                assert not (first & second) - elsewhere, context


def test_harness_does_not_know_the_benchmark():
    for path in Path(weltenbaum.harness.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom):
                assert node.level < 2 and "benchmark" not in (node.module or ""), path.name
            elif isinstance(node, ast.Import):
                assert all("weltenbaum" not in alias.name for alias in node.names), path.name
