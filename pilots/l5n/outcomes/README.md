# External workflow outcome diagnostic

**AgentLogs dataset by RISEN Lab, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).** The modified data contain anonymous within-file group codes, creation seconds, two historical counts and a binary outcome. No source identifiers, author fields, task contents or log entries appear in the extract.

Richards et al. (2026), [AgentLogs: A Dataset for Opening the Black Box of Cloud Agents on GitHub](https://arxiv.org/abs/2608.29204). The [workflow run schema](https://huggingface.co/datasets/risenlab/agentlogs/blob/26d873c4774c19038b3bfe53acf5931bf5d5798f/docs/schema/workflow_run.md) describes GitHub Actions workflow runs linked to cloud agent sessions in public repositories. The collection includes successful API retrievals only. The [dataset card](https://huggingface.co/datasets/risenlab/agentlogs/blob/26d873c4774c19038b3bfe53acf5931bf5d5798f/README.md) gives the scope and release details. This is release 1.0-20261008. The task timing and workflow tables may overlap.

## Selection and intended use

PROTOCOL.md and its local checksum were written before obtaining the workflow parquet. The source has 554,496 rows. Of those, 50 lacked a conclusion and were queued. Another 23,639 were cancelled, 135 had startup failures and 5 otherwise eligible records had an update before creation. The filter further excluded 334,812 rows without 100 previous usable results and 79,332 with historical success counts outside 90–99. See selection.json for the complete audit.

The retained 116,523 rows cover 665 repository groups, 64 distinct count pairs and 4,264 explicit workflow failures. Each query uses the most recent 100 eligible outcomes for its repository, ordered by update time. All those updates strictly precede creation of the query, before rounding. The columns in workflows.csv are:

- `repo` is an arbitrary zero-based integer assigned on first retained appearance.
- `created_s` is creation time rounded down to Unix seconds. Creation ties are resolved using source order at the original precision.
- `prior_success` counts successes among the previous 100.
- `recent_fail` counts failures in the last nine of those 100.
- `failure` is the target. It equals one for an explicit failure and zero for success.

Only the two historical counts are intended as predictive input. Final completion and conclusion determine inclusion retrospectively. Updates are proxies for availability. Histories overlap and observations from one repository may be dependent. Results describe the selected workflow outcomes. They cannot establish safety, intentional misconduct, human review time or field adoption.

## Optional verification from the public source

Use Python 3.12 on Linux. The archived numerical table is ready for offline use. The source parquet includes additional fields, so store it outside the package. Its digest and the local protocol checksum are verified by extract.py before projection.

```sh
sha256sum -c PROTOCOL.sha256
tmpdir="$(mktemp -d)"
python3 -m venv "$tmpdir/venv"
"$tmpdir/venv/bin/python" -m pip install pyarrow==25.0.1
curl -fL https://huggingface.co/datasets/risenlab/agentlogs/resolve/26d873c4774c19038b3bfe53acf5931bf5d5798f/workflow_runs/part_00000_of_00001.parquet -o "$tmpdir/source.parquet"
"$tmpdir/venv/bin/python" extract.py "$tmpdir/source.parquet" "$tmpdir/rebuilt"
cmp workflows.csv "$tmpdir/rebuilt/workflows.csv"
cmp selection.json "$tmpdir/rebuilt/selection.json"
```
