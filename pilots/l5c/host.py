import sys,os,platform,time,json
from pathlib import Path
from importlib.metadata import version
from llama_cpp import llama_print_system_info
def line(path,key):
    return next((t.split(':',1)[1].strip() for t in Path(path).read_text().splitlines() if t.startswith(key)),None)
print(json.dumps(dict(os=platform.platform(),python=sys.version,clock=str(time.get_clock_info('monotonic')),cpu=line('/proc/cpuinfo','model name'),threads=len(os.sched_getaffinity(0)),memory=line('/proc/meminfo','MemTotal'),gpu_layers=int(os.getenv('L5C_LAYERS','0')),isa=llama_print_system_info().decode(),packages={k:version(k) for k in ('llama-cpp-python','numpy','scikit-build-core','ninja','cmake')}),indent=2))
