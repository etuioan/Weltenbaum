# Weltenbaum

A harness around a language model. The model stays fixed and can be swapped, everything learned is meant to live in the harness.

It gives a task to the model, runs the model's commands in a sandbox and checks the result with hidden tests. After each task the model writes down short notes. They go into a SQLite file, and the next task gets the ones that match best in a plain text search. Without a `KnowledgeStore` the harness has no memory, that is the baseline.

- `src/weltenbaum/harness/` is the harness
- `src/weltenbaum/benchmark/` loads tasks, grades them and writes results
- `tasks/dev/` has 20 trial tasks

There is no model adapter yet, so you can check the tasks but not run a real model.

## Run it

You need Python 3.11 and a running Docker.

```bash
pip install -e ".[dev]"
docker pull python:3.12-slim
pytest
python -m weltenbaum.benchmark.check tasks/dev
```
