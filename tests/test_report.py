import pytest

from weltenbaum.benchmark.report import difference, harm, recognition_rate, return_rate
from weltenbaum.benchmark.run import TaskResult


def results(contexts: str, solved: str, numbers: list[int | None] | None = None) -> list[TaskResult]:
    return [
        TaskResult(f"{context}{n}", context, True, mark == "+", True, 1, 0, 0, 0, number, 0, 0)
        for n, (context, mark, number) in enumerate(
            zip(contexts, solved, numbers or [None] * len(contexts), strict=True)
        )
    ]


def test_return_rate_only_counts_tasks_after_a_context_came_back():
    assert return_rate([results("AABAC", "---+-")]) == 1
    assert return_rate([results("AAB", "+++")]) is None
    assert return_rate([results("AB" + "A" * 7, "--" + "+++++--")]) == 1


def test_harm_counts_what_only_the_baseline_solved():
    assert harm([results("ABCD", "+--+")], [results("ABCD", "++-+")]) == 0.25


@pytest.mark.parametrize(
    ("numbers", "expected"),
    [
        ([1, 2, 1, 2], 1),
        ([1, 1, 1, 1], 0.5),
        ([1, 2, 3, 2], 0.75),
        ([None, None, None, None], 0),
    ],
)
def test_recognition_rate(numbers, expected):
    assert recognition_rate([results("ABAB", "----", numbers)]) == expected


def test_difference_pairs_the_same_tasks():
    better, worse = [results("ABCD", "+++-")] * 2, [results("ABCD", "+---")] * 2
    gain, low, high = difference(better, worse)
    assert gain == 0.5
    assert low == 0 and high == 1
