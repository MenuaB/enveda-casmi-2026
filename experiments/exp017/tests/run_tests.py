import inspect, sys, traceback
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import test_f_cells as t
ok=0
for name, fn in inspect.getmembers(t, inspect.isfunction):
    if not name.startswith('test_'): continue
    try:
        fn(); print('PASS', name); ok+=1
    except Exception:
        print('FAIL', name); traceback.print_exc()
print(ok, 'passed')
