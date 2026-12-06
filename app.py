import json, os, secrets, threading
from datetime import datetime, timedelta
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
    *{{box-sizing:border-box}}body{{font:16px system-ui;background:#f1f5f9;color:#17243a;margin:0}}header{{background:#132c46;color:white;padding:24px max(5%,calc((100% - 1000px)/2))}}nav{{display:flex;gap:20px;flex-wrap:wrap;margin-top:14px}}nav a{{color:#dbeafe;text-decoration:none}}main{{max-width:1000px;margin:32px auto;padding:0 20px}}section{{background:white;border:1px solid #dbe3ed;border-radius:12px;padding:24px;margin-bottom:18px}}label{{display:block;margin-top:12px;font-weight:600}}input,textarea{{display:block;width:100%;padding:12px;border:1px solid #aab8ca;border-radius:6px;font:inherit;margin:6px 0 14px}}button{{background:#174c78;color:white;border:0;padding:12px 20px;border-radius:6px;font:inherit;cursor:pointer}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf2f7;padding:16px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px}}h1,h2{{margin-top:0}}small{{color:#52647a}}.result{{font-size:22px;font-weight:bold}}.chart-subtitle{{color:#52647a;margin-top:-8px}}.chart-legend{{display:flex;gap:18px;font-size:14px;margin:16px 0}}.chart-legend span{{display:flex;align-items:center;gap:7px}}.legend-dot{{width:10px;height:10px;border-radius:3px;display:inline-block}}.issued{{background:#2878b9}}.revoked{{background:#e09a42}}.chart{{height:190px;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:10px;border-bottom:1px solid #dbe3ed;padding:8px 0 0}}.chart-day{{min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:7px}}.chart-bars{{height:145px;width:100%;display:flex;align-items:flex-end;justify-content:center;gap:5px;border-bottom:1px solid #edf1f5}}.chart-bar{{width:min(28px,35%);min-height:0;border-radius:5px 5px 0 0}}.chart-day small{{font-size:12px;white-space:nowrap}}.chart-count{{font-size:11px;color:#52647a}}.chart-help{{display:block;margin-top:12px}}@media(max-width:520px){{.chart{{gap:4px}}.chart-day small{{font-size:10px}}.chart-count{{font-size:9px}}.chart-bars{{gap:3px}}}} </style><header><strong>ACADEMIC CREDENTIAL VERIFICATION</strong><nav><a href="/">Dashboard</a><a href="/issue">Issue credential</a><a href="/verify">Verify credential</a><a href="/chain">Blockchain explorer</a><a href="/revoke">Revoke</a></nav></header><main><h1>{title}</h1>{body}<small>Educational prototype · Single authorized demonstration issuer · Use fictional student data only.</small></main></html>''')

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

def dashboard_chart(chain):
    """Build a small, read-only seven-day chart from existing ledger events."""
    today = datetime.now().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    counts = {day: {'issue': 0, 'revoke': 0} for day in days}

    for block in chain:
        event = block.get('event', {})
        kind = event.get('type')
        if kind not in ('issue', 'revoke'):
            continue
        try:
            # blockchain.py stores timestamps in nanoseconds.
            event_day = datetime.fromtimestamp(block['timestamp'] / 1_000_000_000).date()
        except (KeyError, TypeError, ValueError, OSError):
            continue
        if event_day in counts:
            counts[event_day][kind] += 1

    maximum = max((max(values.values()) for values in counts.values()), default=0)
    scale = maximum or 1
    columns = []
    for day in days:
        issued_count = counts[day]['issue']
        revoked_count = counts[day]['revoke']
        issued_height = round(issued_count / scale * 100) if issued_count else 0
        revoked_height = round(revoked_count / scale * 100) if revoked_count else 0
        columns.append(
            '<div class="chart-day">'
            '<div class="chart-bars">'
            f'<div class="chart-bar issued" style="height:{issued_height}%" title="{issued_count} issued"></div>'
            f'<div class="chart-bar revoked" style="height:{revoked_height}%" title="{revoked_count} revoked"></div>'
            '</div>'
            f'<small>{day.strftime("%b %d")}</small>'
            f'<span class="chart-count">{issued_count} / {revoked_count}</span>'
            '</div>'
        )

    return (
        '<section class="chart-section"><h2>Credential activity</h2>'
        '<p class="chart-subtitle">Issue and revocation events over the last 7 days</p>'
        '<div class="chart-legend"><span><i class="legend-dot issued"></i>Issued</span>'
        '<span><i class="legend-dot revoked"></i>Revoked</span></div>'
        '<div class="chart">' + ''.join(columns) + '</div>'
        '<small class="chart-help">Numbers below each day are issued / revoked.</small></section>'
    )


@app.get('/')
def home():
    with lock:
        n=len(ledger.chain); valid=ledger.validate(); issued=sum(b['event']['type']=='issue' for b in ledger.chain)
        chart = dashboard_chart(ledger.chain)
    # Keep the existing dashboard cards and How it works section; the chart is added between them.
    dashboard = f'<div class="grid"><section><small>Blocks</small><h2>{n}</h2></section><section><small>Credentials issued</small><h2>{issued}</h2></section><section><small>Chain integrity</small><h2>{"Valid" if valid else "Invalid"}</h2></section></div>'
    how_it_works = '<section><h2>How it works</h2><p>Issue a signed credential, save its JSON certificate, and submit it on the verification page. Only a random identifier and hash are stored on the ledger. Revocation adds a new block.</p></section>'
    return page('Dashboard', dashboard + chart + how_it_works)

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
