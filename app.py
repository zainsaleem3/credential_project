import json, os, secrets, threading
from html import escape
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from blockchain import Ledger, FIELDS

app = FastAPI(title='Academic Credential Verification')
ledger = Ledger(os.environ.get('LEDGER_DIR','data'))
lock = threading.RLock()
token = secrets.token_urlsafe(32)
admin = os.environ.get('ISSUER_PASSWORD') or secrets.token_urlsafe(12)
print('Demo issuer password:', admin, flush=True)

def page(title,body):
    return HTMLResponse(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><style>
    *{{box-sizing:border-box}}body{{font:16px system-ui;background:#f1f5f9;color:#17243a;margin:0}}header{{background:#132c46;color:white;padding:24px max(5%,calc((100% - 1000px)/2))}}nav{{display:flex;gap:20px;flex-wrap:wrap;margin-top:14px}}nav a{{color:#dbeafe;text-decoration:none}}main{{max-width:1000px;margin:32px auto;padding:0 20px}}section{{background:white;border:1px solid #dbe3ed;border-radius:12px;padding:24px;margin-bottom:18px}}label{{display:block;margin-top:12px;font-weight:600}}input,textarea{{display:block;width:100%;padding:12px;border:1px solid #aab8ca;border-radius:6px;font:inherit;margin:6px 0 14px}}button{{background:#174c78;color:white;border:0;padding:12px 20px;border-radius:6px;font:inherit;cursor:pointer}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf2f7;padding:16px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px}}h1,h2{{margin-top:0}}small{{color:#52647a}}.result{{font-size:22px;font-weight:bold}} </style><header><strong>ACADEMIC CREDENTIAL VERIFICATION</strong><nav><a href="/">Dashboard</a><a href="/issue">Issue credential</a><a href="/verify">Verify credential</a><a href="/chain">Blockchain explorer</a><a href="/revoke">Revoke</a></nav></header><main><h1>{title}</h1>{body}<small>Educational prototype · Single authorized demonstration issuer · Use fictional student data only.</small></main></html>''')

def form(path, content, protected=False):
    return f'<section><form method="post" action="{path}"><input type="hidden" name="csrf" value="{token}">{content}'+ ('<label>Issuer password<input type="password" name="password" required></label>' if protected else '')+'<button>Submit</button></form></section>'

async def read_form(request, protected=False):
    from urllib.parse import parse_qs
    raw = await request.body()
    if len(raw)>100000: raise HTTPException(413)
    values={k:v[0] for k,v in parse_qs(raw.decode(),keep_blank_values=True).items()}
    if not secrets.compare_digest(values.get('csrf',''),token): raise HTTPException(403)
    if protected and not secrets.compare_digest(values.get('password',''),admin): raise HTTPException(403,'Incorrect issuer password')
    return values

@app.get('/')
def home():
    with lock:
        n=len(ledger.chain); valid=ledger.validate(); issued=sum(b['event']['type']=='issue' for b in ledger.chain)
    return page('Dashboard',f'<div class="grid"><section><small>Blocks</small><h2>{n}</h2></section><section><small>Credentials issued</small><h2>{issued}</h2></section><section><small>Chain integrity</small><h2>{"Valid" if valid else "Invalid"}</h2></section></div><section><h2>How it works</h2><p>Issue a signed credential, save its JSON certificate, and submit it on the verification page. Only a random identifier and hash are stored on the ledger. Revocation adds a new block.</p></section>')

@app.get('/issue')
def issue_form():
    labels={'student':'Student name','degree':'Degree or qualification','institution':'Institution','graduation_date':'Graduation date'}
    return page('Issue credential',form('/issue',''.join(f'<label>{labels[k]}<input name="{k}" type="{"date" if k=="graduation_date" else "text"}" required maxlength="200"></label>' for k in FIELDS),True))

@app.post('/issue')
async def issue(request:Request):
    values=await read_form(request,True)
    try:
        with lock: packet=ledger.issue(values)
    except (ValueError,KeyError) as e: return page('Issue failed',f'<section>{escape(str(e))}</section>')
    encoded=escape(json.dumps(packet,indent=2))
    return page('Credential issued',f'<section><p>Copy the JSON below or save it as a JSON file. It contains the credential and its digital signature.</p><textarea id="certificate" rows="18" readonly>{encoded}</textarea><button onclick="const a=document.createElement(\'a\');a.href=URL.createObjectURL(new Blob([document.getElementById(\'certificate\').value],{{type:\'application/json\'}}));a.download=\'credential.json\';a.click();URL.revokeObjectURL(a.href)">Save credential JSON</button></section>')

@app.get('/verify')
def verify_form():
    return page('Verify credential',form('/verify','<label>Paste credential JSON<textarea name="packet" rows="15" required></textarea></label>'))

@app.post('/verify')
async def verify(request:Request):
    values=await read_form(request)
    try:
        with lock: result=ledger.verify(json.loads(values.get('packet','')))
    except (ValueError,TypeError): result='Invalid JSON'
    return page('Verification result',f'<section><p class="result">{escape(result)}</p><a href="/verify">Verify another credential</a></section>')

@app.get('/chain')
def chain():
    with lock:
        blocks=''.join(f'<section><h2>Block {b["index"]} · {escape(b["event"]["type"])}</h2><pre>{escape(json.dumps(b,indent=2))}</pre></section>' for b in ledger.chain)
        status=ledger.validate()
    return page('Blockchain explorer',f'<section>Chain integrity: {"Valid" if status else "Invalid"}</section>'+blocks)

@app.get('/revoke')
def revoke_form():
    return page('Revoke credential',form('/revoke','<label>Credential ID<input name="id" required></label>',True))

@app.post('/revoke')
async def revoke(request:Request):
    values=await read_form(request,True)
    try:
        with lock: ledger.revoke(values.get('id',''))
        result='Credential revoked'
    except ValueError as e: result=str(e)
    return page('Revocation result',f'<section>{escape(result)}</section>')
