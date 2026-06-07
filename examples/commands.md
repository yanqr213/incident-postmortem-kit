# Example Commands

```powershell
python -m pip install -e .
ipm inspect --incident examples\incident.json --timeline examples\timeline.csv --actions examples\actions.csv
ipm report --incident examples\incident.json --timeline examples\timeline.csv --actions examples\actions.csv --format markdown
ipm report --incident examples\incident.json --timeline examples\timeline.csv --actions examples\actions.csv --format json --output postmortem.json
ipm check --incident examples\incident.json --timeline examples\timeline.csv --actions examples\actions.csv --output postmortem.md
ipm init-template --dir scratch\incident
```
