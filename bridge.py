import json, secrets, threading, mimetypes, queue
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
class Bridge:
 def __init__(self):
  self.token=secrets.token_hex(24); self.channel=None; self.accounts={}; self.job=None; self.result=''; self.events=queue.Queue(); outer=self
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*args): pass
   def reply(self,data,code=200):
    b=json.dumps(data,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
   def authorized(self):
    if not secrets.compare_digest(self.headers.get('X-Pulse-Key',''),outer.token):self.reply({'error':'Invalid pairing key'},403);return False
    return True
   def do_GET(self):
    if not self.authorized():return
    path=urlsplit(self.path).path
    if path=='/job':
     j=outer.job;self.reply({k:v for k,v in j.items() if k!='file'} if j else None)
    elif path=='/video' and outer.job:
     j=outer.job; p=Path(j['file'])
     try:
      with p.open('rb') as f:
       self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(p.name)[0] or 'application/octet-stream');self.send_header('Content-Length',str(p.stat().st_size));self.end_headers()
       import shutil;shutil.copyfileobj(f,self.wfile)
     except OSError:pass
    else:self.reply({'ok':True})
   def do_POST(self):
    if not self.authorized():return
    try:
     n=int(self.headers.get('Content-Length','0'));assert 0<n<16000;d=json.loads(self.rfile.read(n))
     if self.path=='/channel':
      platform=d.get('platform','YouTube'); assert platform in ('YouTube','TikTok'); assert isinstance(d.get('id'),str) and 0<len(d['id'])<150; assert isinstance(d.get('name',''),str); assert platform!='YouTube' or d['id'].startswith('UC'); outer.accounts[platform]=d;
      if platform=='YouTube':outer.channel=d
     elif self.path=='/result':
      j=outer.job
      if not j or d.get('transfer_id')!=j.get('transfer_id'):self.reply({'error':'Stale transfer'},409);return
      state=d.get('state');assert state in ('submitted','error')
      outer.result=str(d.get('message',''))[:500]
      outer.events.put(dict(job_id=j['job_id'],platform=j['platform'],state=state));outer.job=None
     else:self.reply({},404);return
     self.reply({'ok':True})
    except Exception:self.reply({'error':'Invalid data'},400)
  self.server=ThreadingHTTPServer(('127.0.0.1',17643),Handler);threading.Thread(target=self.server.serve_forever,daemon=True).start()
