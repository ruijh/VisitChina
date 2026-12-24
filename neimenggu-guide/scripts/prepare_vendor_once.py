import sys,pathlib
p=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(p))
from pipeline.http_utils import request
print(request("https://esm.dev").statusCode) if False else None
