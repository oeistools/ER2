# D33 — What the dispatcher shows and checks

**✅ Resolved 2026-12-03 (the proposal as
written).** The table already
separates an operation from the implementations that compute it (§3.4); missing are a list of
them outside the code and a way for a user to compare backends on their own input.
`docs/DISPATCH_PROPOSAL.md` proposes a generated `docs/DISPATCH.md` and an `er2
--check-backends` diagnostic (D33a–D33d), without changing the language or how the backend is
chosen. The maintainer accepted the four proposals: (a) `docs/DISPATCH.md` is generated
(`make sync-dispatch`, `tools/dispatch_table.py`) with a staleness test; (b) `er2
--check-backends` (`er2/_check.py`, on the `--trace-backend` hook); (c) agreement is `==`,
then `simplify(a - b) == 0`, floating point to the precision asked, with "not compared"
counted apart; (d) the routes for ER2 values stay outside `TABLE` until a third ER2 type
appears.
