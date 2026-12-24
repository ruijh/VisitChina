import shutil,json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from http_utils import ROOT
if __name__=='__main__':
 p=ROOT/'data/tiles/ledger.json';q=ROOT/'data/tiles/ledger-legacy-mvt.json'
 if p.exists() and not q.exists():shutil.copy2(p,q)
