import json, os, secrets, threading
from datetime import datetime, timedelta, timezone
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
    active = {'Dashboard':'/', 'Issue Credential':'/issue', 'Credential issued':'/issue', 'Issue failed':'/issue', 'Verify credential':'/verify', 'Verification result':'/verify', 'Blockchain Explorer':'/chain', 'Revoke credential':'/revoke', 'Revocation Result':'/revoke'}.get(title, '')
    links = ''.join(f'<a href="{path}"'+ (' aria-current="page"' if path == active else '')+f'>{label}</a>' for path,label in [('/', 'Dashboard'),('/issue','Issue credential'),('/verify','Verify Credential'),('/chain','Blockchain Explorer'),('/revoke','Revoke')])
    subtitles = {'Dashboard':'Monitor Credential activity and the integrity of your local ledger.', 'Issue credential':'Create a signed academic record with an authorized issuer.', 'Verify Credential':'Validate a certificate against its signature and ledger record.', 'Blockchain Explorer':'Inspect the cryptographic links between ledger blocks.', 'Revoke credential':'Permanently record a revocation event on the ledger.'}
    subtitle = subtitles.get(title, 'Review the outcome of your credential operation.')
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

    /* Web3 workspace */
    :root {{ --bg:#080b12; --panel:#111722; --muted:#9ba8ba; --green:#a3f875; --cyan:#65ddf4; --danger:#ff8798; }}
    body {{ background:radial-gradient(ellipse at 82% 0%,#142637 0%,transparent 45%),#080b12; }}
    body::before {{ opacity:.35; background-size:48px 48px; }}
    header {{ position:fixed; inset:0 auto 0 0; width:260px; background:#0c111b; border-right:1px solid #263241; border-bottom:0; }}
    .header-wrap {{ padding:28px 19px; height:100%; display:flex; flex-direction:column; }}
    .brand {{ gap:12px; }} .brand-icon {{ flex:none; width:42px; height:42px; color:var(--green); }}
    .brand-title {{ font-size:22px; letter-spacing:-.05em; }} .eyebrow {{ font-size:9px; letter-spacing:.12em; }}
    nav {{ flex-direction:column; gap:6px; margin-top:34px; }}
    nav a {{ background:transparent; border-radius:9px; padding:13px 14px; font-size:14px; color:#aab8ca; }}
    nav a[aria-current="page"] {{ border-color:#3b5941; background:#172a21; }}
    .nav-caption {{ color:#77869a; font-size:10px; letter-spacing:.18em; font-weight:800; margin:30px 14px -23px; }}
    .sidebar-bottom {{ margin-top:auto; border-top:1px solid #253140; padding:20px 8px 0; font-size:12px; color:var(--muted); }}
    .sidebar-bottom b {{ color:var(--green); display:block; margin-bottom:6px; }}
    main {{ max-width:1440px; margin:0 0 0 260px; padding:28px 38px 55px; }}
    .topline {{ display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:24px; color:var(--muted); font-size:12px; }}
    .network {{ display:inline-flex; align-items:center; gap:8px; border:1px solid #34483d; border-radius:99px; padding:7px 12px; color:var(--green); background:#14221c; }}
    .dot {{ width:7px;height:7px;border-radius:50%;background:currentColor; box-shadow:0 0 12px currentColor; }}
    .hero {{ background:linear-gradient(115deg,#162538,#101a28 65%,#163324); border:1px solid #31444d; border-radius:18px; padding:30px; }}
    .hero h1 {{ font-size:clamp(28px,4vw,43px); }} .hero p {{ font-size:14px; }}
    .hero-badge {{ border:0; padding:0; background:none; color:var(--green); font-size:10px; letter-spacing:.16em; }}
    section {{ background:#111722; border:1px solid #263241; border-radius:15px; box-shadow:0 8px 25px #0002; }}
    .grid {{ grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; }}
    .grid section {{ padding:19px; background:#111722; }} .grid section h2 {{ font-size:30px; }}
    .metric-icon {{ color:var(--green); font-size:13px; }} .grid section small {{ letter-spacing:.05em; }}
    .split {{ display:grid; grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); gap:16px; }}
    .section-head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:16px; }} .section-head h2 {{ margin:0; }}
    .event-row {{ display:grid; grid-template-columns:75px 1fr auto; gap:12px; align-items:center; padding:13px 0; border-top:1px solid #263241; font-size:13px; }}
    .mono {{ font-family:ui-monospace,Consolas,monospace; overflow-wrap:anywhere; }}
    .event-row .mono {{ color:var(--muted); }}
    .pill {{ display:inline-block; border:1px solid #344d50; background:#16252e; color:var(--cyan); border-radius:7px; font-size:11px; font-weight:700; padding:4px 8px; text-transform:uppercase; }}
    .pill.issue {{ color:var(--green); background:#1b2b22; border-color:#35533b; }} .pill.revoke {{ color:var(--danger); background:#30202b; border-color:#643442; }}
    .bar {{ height:8px; border-radius:20px; background:#29313f; overflow:hidden; margin:12px 0; }} .bar span {{ display:block; height:100%; background:var(--green); }}
    .muted {{ color:var(--muted); font-size:13px; }}
    .block-card {{ position:relative; }} .block-card + .block-card::before {{ content:'↓'; position:absolute; top:-25px; left:30px; color:var(--green); }}
    .hash-line {{ display:flex; align-items:center; gap:12px; margin:10px 0; }} .hash-line .mono {{ flex:1; min-width:0; color:#b9d9e4; font-size:12px; }}
    details {{ border-top:1px solid #293342; margin-top:18px; padding-top:12px; }} summary {{ cursor:pointer; color:var(--cyan); font-size:13px; }}
    button,.action {{ border-radius:8px; }} button {{ background:var(--green); color:#0c180d; box-shadow:none; }} button:hover {{ box-shadow:0 0 20px #a3f87525; }}
    button.secondary {{ color:var(--cyan); background:#142631; border:1px solid #34505d; box-shadow:none; padding:8px 12px; font-size:12px; }}
    button.danger {{ background:#ff8798; color:#2c0b14; }}
    input,textarea {{ background:#0a101a; border-color:#344253; border-radius:9px; }}
    input[type=file] {{ padding:12px; }} .form-hint {{ color:var(--muted); font-size:13px; margin-bottom:16px; }}
    .result-panel {{ border-left:4px solid var(--green); }} .result-panel.failure {{ border-left-color:var(--danger); }}
    .toast {{ position:fixed; bottom:22px; right:22px; padding:12px 20px; background:#1a2e25; color:var(--green); border:1px solid #4a7752; border-radius:10px; z-index:50; }}
    @media(max-width:1050px) {{ .grid {{grid-template-columns:repeat(2,minmax(0,1fr));}} .split {{grid-template-columns:1fr;}} main {{padding:24px;}} }}
    @media(max-width:760px) {{ header {{position:relative;width:auto;}} .header-wrap {{padding:16px;}} nav {{flex-direction:row; margin-top:12px;}} nav a {{width:auto;padding:8px;font-size:12px;}} .nav-caption,.sidebar-bottom {{display:none;}} main {{margin:0;padding:16px;}} .hero {{padding:20px;}} .grid section {{padding:15px;}} .hash-line {{flex-wrap:wrap;}} }}
</style>
</head>
<body>
<header>
    <div class="header-wrap">
        <div class="brand-row">
            <div class="brand">
                <div class="brand-icon">⛓</div>
                <div class="brand-text">
                    <div class="eyebrow">Academic verification</div>
                    <div class="brand-title">CredChain</div>
                </div>
            </div>
        </div>

        <div class="nav-caption">WORKSPACE</div>
        <nav>
            {links}
        </nav>
        <div class="sidebar-bottom"><b>● Local workspace</b>SHA-256 · Ed25519<br>Single authorized issuer<br>Educational prototype</div>
    </div>
</header>

<main>
    <div class="topline"><span>WORKSPACE / {escape(title.upper())}</span><span class="network"><span class="dot"></span> Local ledger</span></div>
    <div class="hero">
        <div class="hero-top">
            <div class="hero-badge">Cryptographic credential verification</div>
        </div>
        <h1>{title}</h1>
        <p>
            {escape(subtitle)}
        </p>
    </div>

    {body}
    <div class="footer-note">LOCAL DEMO · SHA-256 / Ed25519 · Single authorized issuer · Fictional student data only</div>
</main>
<script>
function notify(message) {{
  const old=document.querySelector('.toast'); if(old) old.remove();
  const node=document.createElement('div'); node.className='toast'; node.setAttribute('role','status'); node.textContent=message; document.body.appendChild(node); setTimeout(()=>node.remove(),2500);
}}
async function copyField(id) {{
  const el=document.getElementById(id); if(!el) return;
  try {{ await navigator.clipboard.writeText(el.value ?? el.textContent); notify('Copied to clipboard'); }} catch(e) {{ notify('Copy unavailable. Select the text manually.'); }}
}}
async function loadJSON(input) {{
  if(!input.files.length) return;
  const file=input.files[0]; if(file.size>45000) {{ notify('File too large for this demo'); input.value=''; return; }}
  try {{ const raw=await file.text(); JSON.parse(raw); document.querySelector('textarea[name=packet]').value=raw; notify('Credential loaded'); }} catch(e) {{ notify('Invalid JSON file'); }}
}}
</script>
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

def dashboard_chart():
    today = datetime.now(timezone.utc).date()

    days = [
        today - timedelta(days=i)
        for i in range(6, -1, -1)
    ]

    counts = {
        day: {"issue": 0, "revoke": 0}
        for day in days
    }

    with lock:
        blocks = list(ledger.chain)

    for block in blocks:
        event = block.get("event", {})
        event_type = event.get("type")

        if event_type not in ("issue", "revoke"):
            continue

        try:
            event_day = datetime.fromtimestamp(
                block["timestamp"] / 1_000_000_000,
                tz=timezone.utc
            ).date()

            if event_day in counts:
                counts[event_day][event_type] += 1
        except (KeyError, TypeError, ValueError, OSError):
            continue

    peak = max(
        (max(v["issue"], v["revoke"]) for v in counts.values()),
        default=1
    )
    peak = max(peak, 1)

    bars = ""

    for day in days:
        issued = counts[day]["issue"]
        revoked = counts[day]["revoke"]

        bars += f"""
        <div style="
            flex:1;
            display:flex;
            flex-direction:column;
            align-items:center;
            gap:8px;
        ">
            <div style="
                height:150px;
                width:100%;
                display:flex;
                align-items:flex-end;
                justify-content:center;
                gap:5px;
                border-bottom:1px solid #344253;
            ">
                <div title="{issued} issued"
                    style="
                    width:20px;
                    height:{issued / peak * 100}%;
                    min-height:{'3px' if issued else '0'};
                    background:#a3f875;
                    border-radius:5px 5px 0 0;
                "></div>

                <div title="{revoked} revoked"
                    style="
                    width:20px;
                    height:{revoked / peak * 100}%;
                    min-height:{'3px' if revoked else '0'};
                    background:#ff8798;
                    border-radius:5px 5px 0 0;
                "></div>
            </div>

            <span style="color:#9ba8ba;font-size:12px;">
                {day.strftime('%a')}
            </span>
        </div>
        """

    return f"""
    <section style="margin-top:18px;">
        <div class="section-head">
            <h2>Credential Activity</h2>
            <span style="font-size:12px;color:#9ba8ba;">
                LAST 7 DAYS
            </span>
        </div>

        <div style="
            display:flex;
            gap:18px;
            margin-bottom:18px;
            font-size:12px;
        ">
            <span style="color:#a3f875;">● Issued</span>
            <span style="color:#ff8798;">● Revoked</span>
        </div>

        <div style="
            display:flex;
            gap:12px;
            align-items:flex-end;
        ">
            {bars}
        </div>
    </section>
    """


@app.get('/')
def home():
    with lock:
        n = len(ledger.chain)
        valid = ledger.validate()
        issued = sum(b['event']['type'] == 'issue' for b in ledger.chain)
        revoked = sum(b['event']['type'] == 'revoke' for b in ledger.chain)
        recent = list(reversed(ledger.chain[-5:]))

    status_class = 'ok' if valid else 'bad'

    rows = ''.join(
        f'<div class="event-row">'
        f'<span class="mono">#{b["index"]:04d}</span>'
        f'<span class="mono">{escape(b["hash"][:18])}…</span>'
        f'<span class="pill {escape(b["event"]["type"])}">'
        f'{escape(b["event"]["type"])}</span></div>'
        for b in recent
    )

    active = max(0, issued - revoked)
    ratio = round(100 * active / issued) if issued else 0

    return page('Dashboard', f'''
        <div class="grid">
            <section>
                <span class="metric-icon">01 / LEDGER</span>
                <small>Total blocks</small>
                <h2>{n}</h2>
            </section>

            <section>
                <span class="metric-icon">02 / RECORDS</span>
                <small>Issued</small>
                <h2>{issued}</h2>
            </section>

            <section>
                <span class="metric-icon">03 / STATUS</span>
                <small>Revoked</small>
                <h2>{revoked}</h2>
            </section>

            <section>
                <span class="metric-icon">04 / INTEGRITY</span>
                <small>Chain status</small>
                <h2 class="{status_class}">
                    {"Valid" if valid else "Invalid"}
                </h2>
            </section>
        </div>

        <div class="split">
            <section>
                <div class="section-head">
                    <h2>Recent ledger activity</h2>
                    <a href="/chain">View all →</a>
                </div>
                {rows}
            </section>

            <section>
                <h2>Credential status</h2>
                <p class="muted">Active records (issued less revoked)</p>
                <h1 class="ok">{active}</h1>
                <div class="bar" role="img" aria-label="{ratio}% active">
                    <span style="width:{ratio}%"></span>
                </div>
                <p class="muted">{ratio}% active · {revoked} revoked</p>
                <div class="actions">
                    <a class="action" href="/issue">+ Issue</a>
                    <a class="action" href="/verify">Verify →</a>
                </div>
            </section>
        </div>

        {dashboard_chart()}

        <section>
            <h2>Credential lifecycle</h2>
            <div class="steps">
                <div class="step">
                    <code>01 / ISSUE</code>
                    <b>Sign credential</b>
                    <span>Authorize and sign a digital certificate.</span>
                </div>

                <div class="step">
                    <code>02 / RECORD</code>
                    <b>Anchor to ledger</b>
                    <span>Record a credential hash and identifier.</span>
                </div>

                <div class="step">
                    <code>03 / VERIFY</code>
                    <b>Check authenticity</b>
                    <span>Validate the signature and revocation status.</span>
                </div>
            </div>
        </section>
    ''')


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
    return page('Credential issued',f'<section><p>Copy the JSON below or save it as a JSON file. It contains the credential and its digital signature.</p><textarea id="certificate" rows="18" readonly>{encoded}</textarea><button class="secondary" onclick="copyField(\'certificate\')">Copy JSON</button> <button onclick="const a=document.createElement(\'a\');a.href=URL.createObjectURL(new Blob([document.getElementById(\'certificate\').value],{{type:\'application/json\'}}));a.download=\'credential.json\';a.click();URL.revokeObjectURL(a.href)">Save credential JSON</button></section>')

@app.get('/verify')
def verify_form():
    return page('Verify credential',form('/verify','<p class="form-hint">Upload a saved certificate or paste its JSON below.</p><label>Upload credential JSON<input type="file" accept=".json,application/json" onchange="loadJSON(this)"></label><label>Credential JSON<textarea name="packet" rows="12" required placeholder="Paste your signed certificate here..."></textarea></label>'))

@app.post('/verify')
async def verify(request:Request):
    values=await read_form(request)
    try:
        with lock: result=ledger.verify(json.loads(values.get('packet','')))
    except (ValueError,TypeError): result='Invalid JSON'
    status_class = "ok" if result == "Valid" else "bad"
    panel_class = "" if result == "Valid" else "failure"
    return page('Verification result',f'<section class="result-panel {panel_class}"><p class="result {status_class}">{escape(result)}</p><a href="/verify">Verify another credential</a></section>')

@app.get('/chain')
def chain():
    with lock:
        status=ledger.validate()
        blocks=''.join(f'''<section class="block-card"><div class="section-head"><h2>Block #{b['index']:04d}</h2><span class="pill {escape(b['event']['type'])}">{escape(b['event']['type'])}</span></div><small>BLOCK HASH</small><div class="hash-line"><span id="hash-{b['index']}" class="mono">{escape(b['hash'])}</span><button class="secondary" onclick="copyField('hash-{b['index']}')">Copy</button></div><small>PREVIOUS HASH</small><div class="hash-line"><span class="mono">{escape(b['previous_hash'])}</span></div><details><summary>Inspect full block JSON and digital signature</summary><pre>{escape(json.dumps(b,indent=2))}</pre></details></section>''' for b in ledger.chain)
    status_class='ok' if status else 'bad'
    return page('Blockchain Explorer',f'<section><div class="section-head"><h2>Ledger integrity</h2><strong class="{status_class}">{"Valid" if status else "Invalid"}</strong></div><p class="muted">Each block links to the previous block through its SHA-256 hash. Expand a block to inspect its signed data.</p></section>'+blocks)

@app.get('/revoke')
def revoke_form():
    return page('Revoke credential',form('/revoke','<p class="form-hint">Revocation is recorded as a new block. This operation cannot be undone in this prototype.</p><label>Credential ID<input name="id" required></label>',True))

@app.post('/revoke')
async def revoke(request:Request):
    values=await read_form(request,True)
    try:
        with lock: ledger.revoke(values.get('id',''))
        result='Credential revoked'
    except ValueError as e: result=str(e)
    status_class='ok' if result=='Credential revoked' else 'bad'
    return page('Revocation result',f'<section><p class="result {status_class}">{escape(result)}</p><a href="/chain">Inspect ledger →</a></section>')
