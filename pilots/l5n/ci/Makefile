PYTHON ?= python3
INPUT ?= ../output/ci.csv
SCORES ?= recorded/inspect.json
ARM ?= new

.PHONY: accept check native
accept: check
	@echo 'L5N_LOCAL_NEXT_STEP'
check:
	@"$(PYTHON)" gate.py "$(INPUT)" "$(SCORES)" "$(ARM)"
native:
	@"$(PYTHON)" native.py "$(INPUT)" "$(SCORES)"
