# Contributing

Thanks for improving Incident Postmortem Kit.

## Local Setup

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## Guidelines

- Keep the CLI offline and deterministic.
- Preserve stable JSON fields where possible.
- Add tests for time parsing, metrics, action checks, report output, and CLI behavior.
- Avoid committing generated postmortem reports, caches, or local incident data.

## Pull Requests

Include the reason for the change, example input/output when behavior changes, and the unittest result.
