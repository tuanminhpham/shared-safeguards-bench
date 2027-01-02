PYTHON ?= python3
INPUT ?= ../outputs/shadow_input.csv
SCORES ?= recorded
BATCH ?= all
ARM ?= new
RULE ?= strict

.PHONY: advance verify native
advance: verify
	@"$(PYTHON)" -B next.py "$(BATCH)" "$(ARM)" "$(RULE)"
verify:
	@"$(PYTHON)" -B gate.py "$(INPUT)" "$(SCORES)" "$(BATCH)" "$(ARM)" "$(RULE)"
native:
	@"$(PYTHON)" -B native.py "$(INPUT)" "$(SCORES)"
