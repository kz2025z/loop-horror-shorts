"""Print each part's length without rendering video. Usage: KOKORO_DIR=... python timing.py EP.json ..."""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline"))
import render as R
for f in sys.argv[1:]:
    ep = json.load(open(f)); E = R.Episode(ep)
    print(f"Part {ep['part']}: total {E.T:.1f}s, end card {E.END:.1f}s")
    for ln in E.lines:
        print(f"  {ln['t0']:5.1f}-{ln['t1']:5.1f} +{ln.get('pause_after',0)}  {ln['say'][:60]}")
