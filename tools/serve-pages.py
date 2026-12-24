from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[1]/'public'
PORT=int(os.environ.get('VISIT_PORT','8088'))
class PagesHandler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT),**kwargs)
    def translate_path(self,path):
        if path=='/VisitChina':path='/VisitChina/'
        if path.startswith('/VisitChina/'):
            path='/'+path[len('/VisitChina/'):]
        return super().translate_path(path)
if __name__=='__main__':
    print(f'Serving http://127.0.0.1:{PORT}/VisitChina/',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),PagesHandler).serve_forever()
