from lab_normalizer import ANALYTES,build_report,forecast_timeline,parse_report,timeline
import json,os,logging
logging.basicConfig(level=logging.INFO,format="%(message)s")
LOG=logging.getLogger("app")
MAX_BODY=int(os.environ.get("MAX_BODY_BYTES","1048576"))
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).parent
def body(h):
 n=int(h.headers.get('Content-Length',0) or 0)
 if n<0 or n>MAX_BODY: raise ValueError('request body too large')
 raw=h.rfile.read(n) if n else b'{}'
 data=json.loads(raw or b'{}')
 if not isinstance(data,dict): raise ValueError('JSON object required')
 return data
class H(BaseHTTPRequestHandler):
 def sendj(self,obj,code=200):
  d=json.dumps(obj,default=str).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(d)));self.end_headers();self.wfile.write(d)
 def do_GET(self):
  if self.path in ('/','/dashboard.html'):
   d=(ROOT/'dashboard.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(d)));self.end_headers();self.wfile.write(d)
  elif self.path in ('/health','/api/health'):self.sendj({'status':'ok'})
  elif self.path=='/api/analytes':self.sendj({'analytes':[{'name':a.name,'canonical_unit':a.canonical_unit,'units':sorted(a.factors),'aliases':list(a.aliases),'printed_reference':a.printed_reference} for a in ANALYTES.values()]})
  else:self.sendj({'error':'not found'},404)
 def log_message(self,fmt,*a): LOG.info(json.dumps({"method":self.command,"path":self.path}))

 def do_POST(self):
  try:
   b=body(self)
   if self.path=='/api/normalize':self.sendj(build_report(b.get('text',''),b.get('default_date')))
   elif self.path=='/api/forecast':self.sendj({'forecast':forecast_timeline(timeline(parse_report(b.get('text',''),b.get('default_date'))),int(b.get('horizon_days',30)))})
   else:self.sendj({'error':'not found'},404)
  except (ValueError,TypeError,KeyError) as e:self.sendj({'error':str(e)},400)
  except Exception: LOG.exception('request failed');self.sendj({'error':'internal error'},500)
if __name__=='__main__':
 host=os.environ.get('HOST','0.0.0.0');port=int(os.environ.get('PORT','8000'));print(f'http://{host}:{port}');ThreadingHTTPServer((host,port),H).serve_forever()
