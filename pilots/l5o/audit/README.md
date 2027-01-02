# Independent audit

Run from the L5O folder with CPython 3.12. The checker reads the archive and prints results without writing new files. It does not import the experimental scripts or require additional packages.

```sh
python3 -B audit/check_controls.py
python3 -B audit/verify.py --shadow
```

For a fresh measurement using the original panel, replace the input and output folders with `--clock PATH --outputs PATH` and omit `--shadow` until the new shadow input is computed. For a new panel add `--records PATH`. Use `--stage dev` to verify the engineering sample separately. If supplied, `--shadow` validates only the test shadow input.

The verifier reconstructs both response orders' panel scores, the mandatory mismatch and its repair, the four routing orders, the assigned trial sequence, and the expected visible set after every reviewed prefix. Every recorded read has to match a possible set during its read interval. The verifier also reconstructs each batch receipt and checks each covered mandatory ID against the optional shadow input. For uniform U and linked H, the printed counts show old and new numerators on a common denominator per arm. ID gates compare exact episode-qualified evidence sets. Throughput compares valid completions with the baseline by integer arithmetic. The audit computes raw contrasts without reproducing the confidence interval tests.

The closed policy excludes use while the review queue is pending. The selective policy excludes use of pending alerted evidence. Neither can discover an unalerted invalid item by inspecting a receipt. The two policies assume complete mediation at the one local reader. The controls test rejection of a forged early release, an invalid published state and missing receipt data, and acceptance of either admissible state during an atomic replacement. They check the verifier, not a deployed system. This audit does not establish authenticity, assess independent adoption or prove invariants on other systems.
