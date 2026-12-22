# Weltenbaum

A harness around a language model. The model stays fixed and can be swapped, everything learned is meant to live in the harness.

It gives a task to the model, runs the model's commands in a sandbox and checks the result with hidden tests. After each task the model writes down short notes. They go into a SQLite file, and the next task gets the ones that match best in a plain text search. Without a `KnowledgeStore` the harness has no memory, that is the baseline.

With `use_contexts` the model first decides which known context a task belongs to, and only notes from that context are loaded. We want to know if that beats plain search.

- `src/weltenbaum/harness/` is the harness
- `src/weltenbaum/benchmark/` loads tasks, grades them and writes results
- `src/weltenbaum/adapters/` talks to the model, any server with the chat completions format works
- `tasks/dev/` has 20 trial tasks

## Run it

You need Python 3.11 and a running Docker.

```bash
pip install -e ".[dev]"
docker pull python:3.12-slim
pytest
python -m weltenbaum.benchmark.check tasks/dev
```

To compare all variants with a real model, with prices in dollars per million tokens:

```bash
export WELTENBAUM_API_KEY=...
python -m weltenbaum.benchmark.pilot tasks/dev results/pilot \
    --base-url https://api.example.com/v1 --model some-model \
    --input-price 1 --output-price 5 --max-cost 10
```

It stops when `--max-cost` is reached. A local server such as Ollama works too, with `--base-url http://localhost:11434/v1` and prices of 0.
