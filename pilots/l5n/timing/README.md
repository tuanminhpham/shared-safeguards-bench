# Task creation times from AgentLogs

**AgentLogs dataset by RISEN Lab, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).** The files in this directory are derived aggregates. The extraction rounds timestamps down to seconds, counts coincident assignments and forms three owner-disjoint, time-disjoint subsets. It omits identifiers and task contents.

Richards, Horikawa, Fan, Kashiwa and Wessel (2026), [AgentLogs: A Dataset for Opening the Black Box of Cloud Agents on GitHub](https://arxiv.org/abs/2608.29204). See the [pinned dataset card](https://huggingface.co/datasets/risenlab/agentlogs/blob/26d873c4774c19038b3bfe53acf5931bf5d5798f/README.md) and [agent task schema](https://huggingface.co/datasets/risenlab/agentlogs/blob/26d873c4774c19038b3bfe53acf5931bf5d5798f/docs/schema/agent_task.md). Release 1.0-20261008 includes activity through September 29, 2026. The collection covers GitHub cloud agent assignments on public repositories from a sampling frame of projects with at least ten stars. It excludes private repositories and local agent work.

## Interpretation

A row is an occupied second. The column `created_s` is the integer quotient of the source `created_at` epoch milliseconds by 1,000. We interpret the stored Arrow timestamp without a timezone as UTC for calendar boundaries. The column `count` gives the number of assignments created in that second. Expand repeated timestamps to retain simultaneous arrivals. Subsecond ordering is lost. This is the task table. A task may have multiple agent sessions.

These times measure task creation. They provide an external timing pattern when applied to the experimental jobs. They cannot identify actual alert times, shared review capacity, safety labels, review durations or deadlines. Pooling assignments across repositories creates a hypothetical shared queue. Tasks, calendar windows and repeated replays may be dependent.

## Frozen counts

| File | Timestamp interval | Tasks | Occupied seconds | Observed days | Full 25-task blocks within days |
|---|---|---:|---:|---:|---:|
| development.csv | May–December 2025 | 37,959 | 35,571 | 227 | 1,415 |
| holdout1.csv | January–April 2026 | 35,656 | 35,300 | 120 | 1,363 |
| holdout2.csv | May–September 2026 | 38,315 | 38,009 | 152 | 1,455 |
| arrivals.csv | Complete source | 363,624 | 352,264 | 502 | 14,307 |

The final column describes available blocks if one restarts at midnight and drops the remainder of each day. It does not specify the study's sampling policy. The full source includes all three subsets and cannot serve as a separate test.

An internal grouping key is the case-folded owner of the repository, parsed from its qualified name. The SHA-256 digest interpreted as a big-endian integer modulo three gives its fixed bucket. Development retains bucket zero before January 1, 2026. The first holdout retains bucket one from January 1 to April 30, 2026. The second retains bucket two from May 1, 2026 onward. Other combinations do not enter these subsets. These are disjoint owner strings and calendar periods. They do not establish disjoint projects after a rename or independent organizations. The extraction projects only the task time and qualified repository key. It never reads task text or individual author fields.

## Optional re-extraction

The frozen CSVs require no network access. For source verification, run the commands below from this directory using Python 3.12 on Linux. The upstream 83,682,890-byte file has SHA-256 `d6754ac41823f9321bbff73ffa06fdd1c395e3c7b082715d2f5ba6792dec85e5`. The script checks the digest and requires a fresh output path for each CSV. The raw input contains additional fields, so keep it outside the package.

```sh
tmpdir="$(mktemp -d)"
python3 -m venv "$tmpdir/venv"
"$tmpdir/venv/bin/python" -m pip install pyarrow==25.0.1
curl -fL https://huggingface.co/datasets/risenlab/agentlogs/resolve/26d873c4774c19038b3bfe53acf5931bf5d5798f/agent_tasks/part_00000_of_00001.parquet -o "$tmpdir/tasks.parquet"
"$tmpdir/venv/bin/python" extract.py "$tmpdir/tasks.parquet" "$tmpdir/rebuilt"
for name in development holdout1 holdout2 arrivals
do
    cmp "$name.csv" "$tmpdir/rebuilt/$name.csv" || exit 1
done
```
