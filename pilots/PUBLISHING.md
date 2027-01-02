# Pilot reports

For each new pilot, publish an English report at `docs/<pilot>/index.html` and link it from the simulator, the other study pages and the repository README. Keep the HTML readable without JavaScript. Use [L5D](../docs/l5d/index.html), [L5E](../docs/l5e/index.html), [L5F](../docs/l5f/index.html), [L5G](../docs/l5g/index.html), [L5H](../docs/l5h/index.html), [L5I](../docs/l5i/index.html), [L5J](../docs/l5j/index.html), [L5K](../docs/l5k/index.html), [L5L](../docs/l5l/index.html), [L5M](../docs/l5m/index.html), [L5N](../docs/l5n/index.html) and [L5O](../docs/l5o/index.html) as working examples.

## Put the findings first

1. Start with a clearly marked main conclusion. State whether the primary comparison succeeded, which constraint matters and how far the result generalizes.
2. Follow with a separate evidence highlight. Show the counts, denominators, comparison conditions and error rates behind the conclusion. Label secondary or exploratory findings.
3. Explain the motivation. Identify a concrete failure mechanism, its consequences and the limits of the analogy to real deployments.
4. State the objective, comparison, endpoint and conditions needed to support the main claim.
5. Describe the experimental scenarios. Specify the agents, observations, available actions, resource limits, arrival patterns, baselines and evaluation split. Distinguish what was measured from what was assumed.
6. Give complete reproduction instructions. Distinguish offline reconstruction from a new run. Include environment, versions, inputs, settings, seeds, commands, checksums and expected output. Include model sources and hardware limitations when relevant.
7. Give detailed results, including baselines, negative results, uncertainty, raw records and a way to inspect or download the data. Separate measured outcomes from simulations and replays.

## Release checks

Use an explicit list of research files. Check text, filenames, archives and metadata for unrelated material before creating any public Git object. Keep the commit message limited to the published experiment. Exclude credentials, private notes, local build products and model weights. Test the downloadable archive after extracting it into an empty directory. Check links, keyboard navigation, data controls, small screens and the deployed page.

For L5C, run `python3 pilots/build_l5c_pages.py` from a clean checkout to regenerate the download, recorded trace data and mirrored summary files. Verify the checksum printed by the build against the page. The study text and its results tables are static. Reconcile them against the recorded measurements if the experiment changes.

For L5D, run `python3 pilots/build_l5d_pages.py` from a clean checkout. The script verifies the manifest, rebuilds the archive and regenerates the trace explorer data and all 18 result files. Check the static summaries against the outputs and test the commands shown on the page.

For L5E, run `python3 -B pilots/build_l5e_pages.py` under CPython 3.12. The script verifies the manifest and regenerates both downloads, batch data and 20 CSV tables. Reconcile the static report with these records. In `pilots/l5e`, run `bash replay.sh` to replay the frozen decisions, check the thread records and compare the result files.

For L5F, run `python3 -B pilots/build_l5f_pages.py` under CPython 3.12. Check the archive digest, the English guide and the 32 CSV tables. In `pilots/l5f`, run `bash tests.sh` and `bash replay.sh raw reproduced`. Preserve the original bilingual test stimuli. Keep the primary panel separate from all later prompt and model changes.

For L5G, run `python3 -B pilots/build_l5g_pages.py` under CPython 3.12. Compare the checksum with the report and check the 48 paired traces and 56 browser tables. The three largest CSV files stay in the study directory and its downloadable archive. After extraction, run `bash smoke.sh quick` and `bash replay.sh raw reconstructed` from the L5G folder. Keep the 48 pilot worlds, 1,296 additional worlds and three timing runs separate.

For L5H, run `python3 -B pilots/build_l5h_pages.py` with CPython 3.12 and NumPy 2.3.5. Verify both interactive cases, six browser tables, the guide and the archive digest. The three largest CSVs are available from the study directory and in the archive. From the extracted L5H directory, run `python3 -B verify.py out` and `N=4 bash replay.sh rebuilt`. Keep the physical capacity screen separate from the deadline checks and mark the replay as an offline analysis of L5G rankings.

For L5I, run `python3 -B pilots/build_l5i_pages.py` under CPython 3.12. Check the two downloads, seven CSV previews, three case comparisons and their round links. The builder creates pairs.csv from the matched primary and control records. From a fresh extraction, enter L5I and run `sha256sum -c SHA256SUMS` and `N=4 bash replay.sh rebuilt` with NumPy 2.3.5. All 12 output files should agree byte for byte. Keep the 2,592 main workloads separate from the 1,296 menu updates and the 800 local gate trials.

For L5J, run `python3 -B pilots/build_l5j_pages.py` under CPython 3.12. Check both downloads, the eight-slot drill, 48 timing rows and 14 CSV previews. In a new extraction enter L5J, run `python3 -B checks.py` and then `J_WORKERS=3 bash reproduce.sh` with NumPy 2.3.5. Every table and fixture should agree byte for byte. Count the 28 shared workloads once across the two third-model variants. Distinguish alternative diagnoses of a single failure from a simultaneous withdrawal.

For L5K, run `python3 -B pilots/build_l5k_pages.py` under CPython 3.12. Check the two downloads, the review controls and all 15 CSV previews. From a fresh extraction, enter L5K and run `bash replay.sh`. Compare the regenerated tables and standalone explorer byte for byte. Keep the 28 synthetic case families distinct from their repeated presentations. Report the prompt and model controls alongside the primary reversal. Distinguish local model scores from simulated independent reviews and the mathematical example.

For L5L, use CPython 3.12 and NumPy 2.3.5 to run `python3 -B pilots/build_l5l_pages.py`. Verify both downloads, the 396 configurations and 23 table previews, including the two Inspect AI runs. Extract the archive into an empty directory, enter L5L and run `bash replay.sh`. Repeat the optional Inspect checks using integration/README.md. Distinguish the 1,030-case omission analysis from the 928-case replacement test. Identify exploratory thresholds and report the deduplication and FaithBench controls. Retain the separate data licenses.

For L5M, run `python3 -B pilots/build_l5m_pages.py` under CPython 3.12. Check the archive, guide, standalone explorer and 41 table previews. Compare all six thresholds and three answer keys plus their pooled view. From a clean extraction, run `bash replay.sh` inside L5M with NumPy 2.3.5. Compare the primary JSON with `python3 -B panel/independent.py`. Keep the shared blind vote, repeated presentations, numerical checks and two repetitions of the same 52 jobs separate. Distinguish induced roster changes from the published METR release comparison. Follow REPRODUCE.md for native library checks and new model inference.

For L5N, run `python3 -B pilots/build_l5n_pages.py` under CPython 3.12. Check the report, standalone explorer, reproduction guide, archive digest and data previews. Extract the archive into an empty directory. Run `bash replay.sh` in L5N with NumPy 2.3.5 and GNU Make. Confirm the decisions and controls. Keep the 900 simulated pairs distinct from the 7,200 primary clock attempts and 9,000 exploratory attempts on the same cases. Report losses and recoveries separately. Distinguish actual workflow outcomes from simulated review on public arrival schedules. Follow REPRODUCE.md for fresh inference, timing measurements and native Inspect tests.

For L5O, run `python3 -B pilots/build_l5o_pages.py` with CPython 3.12. Verify the ZIP checksum and compare the standalone explorer, the six-wave trace and all 35 table previews. Extract the ZIP to an empty directory and run `bash replay.sh` inside L5O with NumPy 2.3.5 and GNU Make. Separate the 21,600 drills with a guaranteed alert from the 50,400 policy trials. Count each root once for inference. Preserve the five-point criterion, the two decisions for each candidate and the limits of the public data projection. See REPRODUCE.md for fresh scoring, timing and native workflow checks.
