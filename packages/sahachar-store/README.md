# sahachar-store

Sahachar's storage (ADR 0007). The case record is kept in Postgres as an append-only log
of events, in the `sahachar` schema; a case is loaded by replaying its events through the
engine, which re-checks every fact against its evidence.

```python
from sahachar_store import CaseStore, connect, migrate

engine = connect("postgresql://…")
migrate(engine)
store = CaseStore(engine)
store.save(case)  # appends the events not yet stored
case = store.load("case-1")
```
