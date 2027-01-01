# Pilot reports

For each new pilot, publish an English report at `docs/<pilot>/index.html` and link it from the simulator, the other study pages and the repository README. Keep the HTML readable without JavaScript. Use [L5C](../docs/l5c/index.html) as a working example.

## Put the findings first

1. Start with a clearly marked main conclusion. State whether the primary comparison succeeded, which constraint matters and how far the result generalizes.
2. Follow with a separate evidence highlight. Show the counts, denominators, comparison conditions and error rates behind the conclusion. Label secondary or exploratory findings.
3. Give complete reproduction instructions. Distinguish offline reconstruction from a new run. Include environment, versions, inputs, settings, seeds, commands, checksums and expected output. Include model sources and hardware limitations when relevant.
4. Give detailed results, including baselines, negative results, uncertainty, raw records and a way to inspect or download the data. Separate measured outcomes from simulations and replays.

## Release checks

Use an explicit list of research files. Check text, filenames, archives and metadata for unrelated material before creating any public Git object. Keep the commit message limited to the published experiment. Exclude credentials, private notes, local build products and model weights. Test the downloadable archive after extracting it into an empty directory. Check links, keyboard navigation, data controls, small screens and the deployed page.

For L5C, run `python3 pilots/build_l5c_pages.py` from a clean checkout to regenerate the download, recorded trace data and mirrored summary files. Verify the checksum printed by the build against the page. The study text and its results tables are static. Reconcile them against the recorded measurements if the experiment changes.
