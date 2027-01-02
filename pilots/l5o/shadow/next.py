"""The next stage performs an inert local arithmetic check and emits a receipt."""
import json,sys
batch,arm,rule = sys.argv[1:]
assert sum(i*i for i in range(1,101))==338350
print(json.dumps(dict(step='validated',batch=batch,arm=arm,rule=rule),sort_keys=True))
