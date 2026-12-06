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

def page(title, body):
    active = {'Dashboard':'/', 'Issue credential':'/issue', 'Credential issued':'/issue', 'Issue failed':'/issue', 'Verify credential':'/verify', 'Verification result':'/verify', 'Blockchain explorer':'/chain', 'Revoke credential':'/revoke', 'Revocation result':'/revoke'}.get(title, '')
    links = ''.join(f'<a href="{path}"'+ (' aria-current="page"' if path == active else '')+f'>{label}</a>' for path,label in [('/', 'Dashboard'),('/issue','Issue credential'),('/verify','Verify credential'),('/chain','Blockchain explorer'),('/revoke','Revoke')])
    return HTMLResponse(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
    * {{
        box-sizing: border-box;
    }}

    :root {{
        --bg: #07111f;
        --bg2: #0b1628;
        --panel: rgba(12, 24, 42, 0.88);
        --panel-2: rgba(15, 32, 58, 0.92);
        --border: rgba(74, 222, 128, 0.22);
        --text: #e6f1ff;
        --muted: #8aa0bf;
        --green: #4ade80;
        --green-2: #22c55e;
        --cyan: #22d3ee;
        --blue: #60a5fa;
        --danger: #fb7185;
        --shadow: 0 0 0 1px rgba(74, 222, 128, 0.08), 0 10px 30px rgba(0, 0, 0, 0.35);
    }}

    body {{
        margin: 0;
        font: 16px/1.5 system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif;
        color: var(--text);
        background:
            radial-gradient(circle at top left, rgba(34, 211, 238, 0.14), transparent 28%),
            radial-gradient(circle at top right, rgba(74, 222, 128, 0.16), transparent 24%),
            linear-gradient(135deg, #040b15 0%, #07111f 45%, #0a1628 100%);
        min-height: 100vh;
    }}

    body::before {{
        content: "";
        position: fixed;
        inset: 0;
        background-image:
            linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
        background-size: 40px 40px;
        pointer-events: none;
        opacity: 0.18;
    }}

    header {{
        position: sticky;
        top: 0;
        z-index: 10;
        background: rgba(4, 11, 21, 0.82);
        backdrop-filter: blur(14px);
        border-bottom: 1px solid rgba(96, 165, 250, 0.14);
    }}

    .header-wrap {{
        max-width: 1180px;
        margin: 0 auto;
        padding: 22px 24px 18px;
    }}

    .brand-row {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
    }}

    .brand {{
        display: flex;
        align-items: center;
        gap: 14px;
    }}

    .brand-icon {{
        width: 48px;
        height: 48px;
        border-radius: 14px;
        display: grid;
        place-items: center;
        font-size: 22px;
        background: linear-gradient(135deg, rgba(34, 211, 238, 0.22), rgba(74, 222, 128, 0.22));
        border: 1px solid rgba(74, 222, 128, 0.24);
        box-shadow: 0 0 25px rgba(34, 211, 238, 0.10);
    }}

    .brand-text {{
        display: flex;
        flex-direction: column;
        gap: 2px;
    }}

    .eyebrow {{
        font-size: 12px;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        color: var(--green);
        font-weight: 700;
    }}

    .brand-title {{
        font-size: 20px;
        font-weight: 800;
        letter-spacing: 0.02em;
    }}

    .tag {{
        padding: 8px 12px;
        border-radius: 999px;
        background: rgba(74, 222, 128, 0.10);
        border: 1px solid rgba(74, 222, 128, 0.26);
        color: #bff7d0;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        white-space: nowrap;
    }}

    nav {{
        display: flex;
        gap: 12px;
        flex-wrap: wrap;
        margin-top: 18px;
    }}

    nav a {{
        text-decoration: none;
        color: var(--text);
        padding: 10px 14px;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid transparent;
        transition: 0.2s ease;
        font-weight: 600;
    }}

    nav a:hover {{
        color: white;
        border-color: rgba(34, 211, 238, 0.30);
        background: rgba(34, 211, 238, 0.08);
        box-shadow: 0 0 18px rgba(34, 211, 238, 0.08);
    }}

    main {{
        max-width: 1180px;
        margin: 34px auto 60px;
        padding: 0 24px;
        position: relative;
        z-index: 1;
    }}

    .hero {{
        margin-bottom: 22px;
        padding: 28px;
        border-radius: 24px;
        background: linear-gradient(135deg, rgba(14, 28, 49, 0.95), rgba(9, 20, 36, 0.92));
        border: 1px solid rgba(96, 165, 250, 0.16);
        box-shadow: var(--shadow);
    }}

    .hero-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
        margin-bottom: 10px;
    }}

    .hero-badge {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 8px 12px;
        border-radius: 999px;
        background: rgba(34, 211, 238, 0.10);
        border: 1px solid rgba(34, 211, 238, 0.22);
        color: #b8f5ff;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }}

    h1 {{
        margin: 0;
        font-size: clamp(30px, 5vw, 50px);
        line-height: 1.08;
        letter-spacing: -0.03em;
    }}

    .hero p {{
        margin: 10px 0 0;
        color: var(--muted);
        max-width: 760px;
        font-size: 16px;
    }}

    section {{
        background: var(--panel);
        border: 1px solid rgba(96, 165, 250, 0.14);
        border-radius: 20px;
        padding: 24px;
        margin-bottom: 18px;
        box-shadow: var(--shadow);
    }}

    .grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
        gap: 18px;
        margin-bottom: 18px;
    }}

    .grid section {{
        margin-bottom: 0;
        background: linear-gradient(180deg, rgba(16, 31, 54, 0.94), rgba(10, 22, 39, 0.94));
    }}

    h2 {{
        margin: 0 0 10px;
        font-size: 18px;
        color: #f5fbff;
    }}

    h3 {{
        margin: 0 0 10px;
    }}

    label {{
        display: block;
        margin-top: 14px;
        margin-bottom: 6px;
        color: #d9e7ff;
        font-weight: 700;
        font-size: 15px;
    }}

    input, textarea {{
        width: 100%;
        display: block;
        margin: 0 0 12px;
        padding: 14px 16px;
        color: var(--text);
        background: rgba(6, 15, 28, 0.85);
        border: 1px solid rgba(96, 165, 250, 0.20);
        border-radius: 14px;
        outline: none;
        font: inherit;
        transition: 0.2s ease;
    }}

    input:focus, textarea:focus {{
        border-color: rgba(34, 211, 238, 0.7);
        box-shadow: 0 0 0 4px rgba(34, 211, 238, 0.10);
    }}

    button {{
        margin-top: 6px;
        padding: 13px 18px;
        border: 0;
        border-radius: 14px;
        font: inherit;
        font-weight: 800;
        letter-spacing: 0.01em;
        cursor: pointer;
        color: #04121d;
        background: linear-gradient(135deg, var(--green), var(--cyan));
        box-shadow: 0 10px 24px rgba(34, 211, 238, 0.16);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}

    button:hover {{
        transform: translateY(-1px);
        box-shadow: 0 12px 28px rgba(34, 211, 238, 0.22);
    }}

    p {{
        color: #d5e3f8;
        margin: 0 0 10px;
    }}

    small {{
        display: block;
        margin-top: 14px;
        color: var(--muted);
        font-size: 13px;
    }}

    pre {{
        margin: 12px 0 0;
        padding: 18px;
        border-radius: 16px;
        overflow-x: auto;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        background: rgba(5, 12, 23, 0.96);
        border: 1px solid rgba(74, 222, 128, 0.16);
        color: #b9fbc0;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 14px;
        line-height: 1.55;
    }}

    a {{
        color: var(--cyan);
    }}

    .result {{
        font-size: 26px;
        font-weight: 900;
        color: var(--green);
        letter-spacing: -0.02em;
    }}

    .footer-note {{
        margin-top: 16px;
        padding: 14px 18px;
        border-radius: 16px;
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.06);
        color: var(--muted);
    }}

    @media (max-width: 640px) {{
        .header-wrap {{
            padding: 18px 16px 16px;
        }}

        main {{
            padding: 0 16px;
        }}

        .hero {{
            padding: 22px;
        }}

        section {{
            padding: 18px;
        }}

        nav a {{
            width: 100%;
            text-align: center;
        }}
    }}

    :root {{ color-scheme: dark; }}
    nav a[aria-current="page"] {{ color: var(--green); border-color: var(--green); background: rgba(74,222,128,.08); }}
    .grid section {{ position:relative; overflow:hidden; padding:24px; }}
    .grid section::after {{ content:""; position:absolute; width:96px; height:96px; right:-30px; top:-34px; border:1px solid rgba(34,211,238,.25); border-radius:24px; transform:rotate(35deg); pointer-events:none; }}
    .grid section h2 {{ font-size:36px; letter-spacing:-.05em; margin:8px 0 0; font-variant-numeric:tabular-nums; }}
    .grid section small {{ margin:0; text-transform:uppercase; letter-spacing:.1em; font-size:11px; }}
    .ok {{ color:var(--green)!important; }}
    .bad {{ color:var(--danger)!important; }}
    .metric-icon {{ color:var(--cyan); font-family:monospace; font-size:18px; margin-bottom:16px; display:block; }}
    .actions {{ display:flex; gap:12px; flex-wrap:wrap; margin-top:20px; }}
    .action {{ display:inline-block; text-decoration:none; padding:11px 16px; border:1px solid rgba(34,211,238,.4); border-radius:12px; font-weight:700; }}
    .action:hover {{ background:rgba(34,211,238,.10); }}
    .steps {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin-top:20px; }}
    .step {{ background:rgba(5,12,23,.6); border:1px solid rgba(96,165,250,.18); padding:16px; border-radius:14px; }}
    .step b {{ display:block; margin:8px 0; }}
    .step span {{ color:var(--muted); font-size:13px; }}
    .step code {{ color:var(--green); }}
    textarea {{ font-family:ui-monospace,Consolas,monospace; font-size:14px; }}
    :focus-visible {{ outline:2px solid var(--cyan); outline-offset:3px; }}
    .hero {{ position:relative; overflow:hidden; }}
    .hero::after {{ content:""; position:absolute; right:-40px; top:-60px; width:190px; height:190px; border:1px solid rgba(34,211,238,.14); border-radius:40px; transform:rotate(35deg); pointer-events:none; }}
    .footer-note {{ font-size:12px; }}
    input[type="hidden"] {{ display:none; }}
</style>
</head>
<body>
<header>
    <div class="header-wrap">
        <div class="brand-row">
            <div class="brand">
                <div class="brand-icon">⛓</div>
                <div class="brand-text">
                    <div class="eyebrow">Blockchain secured</div>
                    <div class="brand-title">Academic Credential Verification</div>
                </div>
            </div>
        </div>

        <nav>
            {links}
        </nav>
    </div>
</header>

<main>
    <div class="hero">
        <div class="hero-top">
            <div class="hero-badge">Cryptographic credential verification</div>
        </div>
        <h1>{title}</h1>
        <p>
            Secure academic credential issuance and verification powered by hashing,
            digital signatures and a tamper-evident local ledger.
        </p>
    </div>

    {body}
    <div class="footer-note">LOCAL DEMO · SHA-256 / Ed25519 · Single authorized issuer · Fictional student data only</div>
</main>
</body>
</html>''')

def form(path, content, protected=False):
    return f'<section><form method="post" action="{path}"><input type="hidden" name="csrf" value="{token}">{content}'+ ('<label>Issuer password<input type="password" name="password" required></label>' if protected else '')+f'<button>{ {"/issue":"Issue signed credential","/verify":"Verify authenticity","/revoke":"Revoke credential"}.get(path,"Submit")}</button></form></section>'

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
    status_class = 'ok' if valid else 'bad'
    return page('Dashboard',f'<div class="grid"><section><span class="metric-icon">[ 01 ]</span><small>Total blocks</small><h2>{n}</h2></section><section><span class="metric-icon">[ 02 ]</span><small>Credentials issued</small><h2>{issued}</h2></section><section><span class="metric-icon">[ 03 ]</span><small>Chain integrity</small><h2 class="{status_class}">{"Valid" if valid else "Invalid"}</h2></section></div><section><h2>Credential lifecycle</h2><div class="steps"><div class="step"><code>01 / ISSUE</code><b>Sign credential</b><span>Authorize and sign a digital certificate.</span></div><div class="step"><code>02 / RECORD</code><b>Anchor to ledger</b><span>Record a credential hash and identifier.</span></div><div class="step"><code>03 / VERIFY</code><b>Check authenticity</b><span>Validate the signature and revocation status.</span></div></div><div class="actions"><a class="action" href="/issue">Issue credential →</a><a class="action" href="/verify">Verify credential →</a><a class="action" href="/chain">Explore ledger →</a></div></section>')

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
    status_class = "ok" if result == "Valid" else "bad"
    return page('Verification result',f'<section><p class="result {status_class}">{escape(result)}</p><a href="/verify">Verify another credential</a></section>')

@app.get('/chain')
def chain():
    with lock:
        blocks=''.join(f'<section><h2>Block {b["index"]} · {escape(b["event"]["type"])}</h2><pre>{escape(json.dumps(b,indent=2))}</pre></section>' for b in ledger.chain)
        status=ledger.validate()
    status_class = "ok" if status else "bad"
    return page('Blockchain explorer',f'<section>Chain integrity: <strong class="{status_class}">{"Valid" if status else "Invalid"}</strong></section>'+blocks)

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
