
import importlib, sys
for m in ['shapely','PIL','numpy','requests']:
    try:
        mod = importlib.import_module(m); print(m, 'OK', getattr(mod,'__version__',''))
    except Exception as e:
        print(m, 'MISSING', type(e).__name__, str(e)[:80])
