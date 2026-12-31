# exp24 — X-bar and Merge/Copy

Starting from the frozen exp23 minimum, all candidates use the same lexicons, repair entries and 20,435 observed language–text pairs. Eligibility requires identical Boolean decisions before repairs on every pair. The score counts the executable ZIP and the mixed-judgment residual. A separate control repackages exp23 using the same source codecs as the candidates.

| Candidate | Change |
| --- | --- |
| X-bar | Shared noun, intermediate and phrase projections for English and Mandarin. The explicit variant also shares head ordering with Japanese counter phrases. |
| Merge/Copy | Explicit upper and lower chart sites for selected English questions and relatives, and Mandarin in-situ adverbial questions and prenominal relatives. The existing gap and lexical licensing still apply. |
| Compact | Projection templates and a surface compilation of upper/lower pronunciation without extra chart nodes. |
| Extended | Compact nominal projections plus English auxiliary and Mandarin verbal projections. |

The English and Mandarin copy sites reuse the original gap eligibility rules. Japanese participation is limited to the counter phrase projection.

[Full scores and decisions](evaluation/results.json) · [Executable archives](archives/)

```sh
PYTHONPATH=src uv run python -m workspace.exp_24 --output /tmp/exp24
```
