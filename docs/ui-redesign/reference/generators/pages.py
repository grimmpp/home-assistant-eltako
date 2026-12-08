"""Generate the expert pages of the canvas from one shell, so they look and behave alike."""
import os

OUT = '/home/claude/design/project'

HEAD = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title} – expert view</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&amp;family=Roboto+Mono:wght@400;500&amp;display=swap">
<style>
body{{margin:0;background:#f3f5f8}}
a{{color:#1d5aa6}}a:hover{{color:#123f78}}
.card{{background:#fff;border:1px solid #dce2ea;border-radius:12px}}
.btn{{font:inherit;font-size:13px;font-weight:500;border-radius:8px;padding:8px 12px;border:1px solid #c9d2de;background:#fff;color:#22303f;cursor:pointer;min-height:36px;display:inline-flex;align-items:center;gap:6px;text-decoration:none}}
.primary{{background:#1d5aa6;border-color:#1d5aa6;color:#fff}}
.chip{{font-size:11px;font-weight:500;border-radius:999px;padding:2px 8px;display:inline-block;white-space:nowrap}}
.ok{{background:#e3f3e7;color:#1f6b33}}.warn{{background:#fff3e0;color:#9a4a00}}.bad{{background:#fde8e6;color:#b42318}}.info{{background:#e6eef8;color:#1d5aa6}}.grey{{background:#eef1f5;color:#384656}}
.muted{{color:#5b6878}}
.mono{{font-family:'Roboto Mono',monospace;font-size:12.5px}}
.h3{{font-size:15px;font-weight:500;margin:0}}
th{{font-size:12px;font-weight:500;color:#5b6878;text-align:left;padding:9px 10px;border-bottom:1px solid #dce2ea;white-space:nowrap}}
td{{font-size:13px;padding:8px 10px;border-bottom:1px solid #eef1f5;vertical-align:top}}
</style>
</helmet>
<div style="font-family:Roboto,system-ui,sans-serif;color:#1f2a37;display:flex;flex-wrap:wrap;min-height:100%;background:#f3f5f8">
  <div style="flex:0 0 230px"><dc-import name="ExpertNav" active="{active}" hint-size="230px,1000px"></dc-import></div>
  <main style="flex:999 1 700px;min-width:0;padding:24px 28px 40px;box-sizing:border-box;display:flex;flex-direction:column;gap:16px">
    <div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:12px">
      <div style="flex:1 1 320px">
        <h1 style="margin:0;font-size:24px;font-weight:500">{title}</h1>
        <p class="muted" style="margin:3px 0 0;font-size:13px">{subtitle}</p>
      </div>
      {actions}
    </div>
{body}
  </main>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{h}}}}}'>
class Component extends DCLogic {{
{script}
}}
</script>
</body>
</html>
'''

EMPTY = '  renderVals() { return {}; }'

PAGES = []


def page(file, active, title, subtitle, actions, body, script=EMPTY, h=1000):
    PAGES.append((file, dict(active=active, title=title, subtitle=subtitle, actions=actions,
                             body=body, script=script, h=h)))


# ------------------------------------------------------------------ overview
page('XOverview.dc.html', 'overview', 'Overview', 'How your installation is doing – and what needs you',
     '<a href="WizardStart.dc.html" class="btn primary">+ Add</a>',
     '''    <section class="card" style="padding:16px 18px;display:flex;align-items:center;gap:16px;border-color:#9fd3ad;background:#f4fbf6">
      <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#2e8540" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 9.5"/></svg>
      <div style="flex:1"><div style="font-size:17px;font-weight:500">Everything works – 4 things could be better</div><div class="muted" style="font-size:13px">3 of 4 gateways connected · 201 devices (3 buses + USB300) · last telegram 4 s ago · 0 errors in the last 24 h</div></div>
      <a href="XLogs.dc.html" class="btn">Open logs</a>
    </section>
    <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500;color:#9a4a00">3/4</div><div class="muted" style="font-size:13px">gateways · FAM14 2.OG not connected</div></div>
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500">201</div><div class="muted" style="font-size:13px">devices · EG 61 · 1.OG 70 · 2.OG 66 · USB300 4</div></div>
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500">55 / min</div><div class="muted" style="font-size:13px">telegrams (bus polling not counted)</div></div>
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500">1</div><div class="muted" style="font-size:13px">address heard, not configured (00-00-18-01)</div></div>
    </div>
    <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start">
      <section class="card" style="flex:1 1 520px;padding:16px 18px;display:flex;flex-direction:column;gap:10px">
        <h2 class="h3">Needs your attention</h2>
        <div style="display:flex;align-items:center;gap:10px;font-size:14px"><span class="chip bad">gateway</span><span style="flex:1">FAM14 2.OG FF-D0-30-00 (Id: 4) is not connected – 66 imported devices wait for it</span><a href="XGateways.dc.html" class="btn">Buses &amp; radio</a></div>
        <div style="display:flex;align-items:center;gap:10px;font-size:14px"><span class="chip warn">sender</span><span style="flex:1">Bus 1.OG – Home Assistant’s senders are not in the 58 actuators yet (imported from PCT14)</span><a href="WizardBus.dc.html" class="btn">Teach in</a></div>
        <div style="display:flex;align-items:center;gap:10px;font-size:14px"><span class="chip warn">travel time</span><span style="flex:1">36 shutter channels (FSB14 EG, 1.OG, 2.OG) use the default of 25 s</span><a href="WizardCover.dc.html" class="btn">Measure</a></div>
        <div style="display:flex;align-items:center;gap:10px;font-size:14px"><span class="chip info">found</span><span style="flex:1">00-00-18-01 is taught into FSB14 R9 (1.OG) – unknown sender, not imported</span><a href="XTelegrams.dc.html" class="btn">Identify</a></div>
        <div style="display:flex;align-items:center;gap:10px;font-size:14px"><span class="chip warn">sender</span><span style="flex:1">Gartensteckdose (FSR61NP via USB300, −86 dBm) is not taught in yet</span><a href="WizardActuator.dc.html" class="btn">Teach in</a></div>
      </section>
      <section class="card" style="flex:1 1 360px;padding:16px 18px;display:flex;flex-direction:column;gap:10px">
        <div style="display:flex;align-items:center;gap:10px"><h2 class="h3" style="flex:1">Plug &amp; play</h2><span class="chip grey">off</span><button class="btn">Turn on</button></div>
        <p class="muted" style="margin:0;font-size:13px">Finds a newly plugged-in gateway, reads its bus and adds every device that is identified beyond doubt. Nothing is written into a device.</p>
        <ol style="list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;font-size:12px">
          <li class="card" style="padding:8px"><b>1 Gateway</b><div class="muted">ports &amp; mDNS</div></li>
          <li class="card" style="padding:8px"><b>2 Bus</b><div class="muted">positions &amp; memories</div></li>
          <li class="card" style="padding:8px"><b>3 Devices</b><div class="muted">only certain ones</div></li>
        </ol>
        <div style="display:flex;gap:8px"><button class="btn primary">Detect now</button><button class="btn">Detect + re-read all buses</button></div>
      </section>
    </div>
    <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:10px">
      <div style="display:flex;align-items:center;gap:10px"><h2 class="h3" style="flex:1">Gateways</h2><a href="XGateways.dc.html" class="btn">Buses &amp; radio</a></div>
      <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px">
        <div class="card" style="padding:12px 14px;display:flex;gap:12px;align-items:center"><span class="chip ok">connected</span><div style="flex:1"><b>FAM14 EG</b> <span class="muted">· bus EG + radio · ESP2</span><div class="muted mono">/dev/ttyUSB0 · FF-D0-10-00</div></div><div style="text-align:right;font-size:12px" class="muted">31 / min<br>last 4 s ago</div></div>
        <div class="card" style="padding:12px 14px;display:flex;gap:12px;align-items:center"><span class="chip ok">connected</span><div style="flex:1"><b>FAM14 1.OG</b> <span class="muted">· bus 1.OG + radio · ESP2</span><div class="muted mono">/dev/ttyUSB1 · FF-D0-20-80</div></div><div style="text-align:right;font-size:12px" class="muted">24 / min<br>last 9 s ago</div></div>
        <div class="card" style="padding:12px 14px;display:flex;gap:12px;align-items:center"><span class="chip bad">not connected</span><div style="flex:1"><b>FAM14 2.OG</b> <span class="muted">· bus 2.OG · imported</span><div class="muted mono">/dev/ttyUSB-imported-4 · FF-D0-30-00</div></div><div style="text-align:right;font-size:12px" class="muted">–<br>never</div></div>
        <div class="card" style="padding:12px 14px;display:flex;gap:12px;align-items:center"><span class="chip ok">connected</span><div style="flex:1"><b>USB300</b> <span class="muted">· radio only · ESP3</span><div class="muted mono">/dev/ttyUSB2 · FF-80-12-00</div></div><div style="text-align:right;font-size:12px" class="muted">9 / min<br>−58 … −88 dBm</div></div>
      </div>
    </section>''', h=1000)

# ------------------------------------------------------------------ gateways
page('XGateways.dc.html', 'gateways', 'Gateways', 'The connections between Home Assistant and your ELTAKO devices',
     '<a href="WizardBusGateway.dc.html" class="btn primary">+ Add gateway</a>',
     '''    <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px">
      <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px">
        <div style="display:flex;align-items:center;gap:10px"><span class="chip ok">connected</span><h2 class="h3" style="flex:1">FAM14 · gateway 0</h2><span class="chip info">sends for 18 devices</span></div>
        <dl style="display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:0;font-size:13px">
          <dt class="muted">Type</dt><dd style="margin:0">Bus gateway with radio (series 14)</dd>
          <dt class="muted">Port</dt><dd class="mono" style="margin:0">/dev/ttyAMA10 · ESP2 · auto reconnect on</dd>
          <dt class="muted">Base ID</dt><dd class="mono" style="margin:0">FF-AA-80-00 <span class="muted">(+00…+7F, 9 used)</span></dd>
          <dt class="muted">Bus</dt><dd style="margin:0">4 actuators · 10 channels · read 2 min ago</dd>
          <dt class="muted">Traffic</dt><dd style="margin:0">31 telegrams / min · delay 0.01 s · last 4 s ago</dd>
          <dt class="muted">Signal strength</dt><dd class="muted" style="margin:0">not reported by ESP2 gateways</dd>
        </dl>
        <label style="display:flex;gap:10px;align-items:center;font-size:13px">Repeater mode <select style="font:inherit;font-size:13px;padding:5px 8px;border:1px solid #c9d2de;border-radius:6px"><option>off</option><option>level 1</option><option>level 2</option></select><span class="muted">sent to the FAM14 when changed</span></label>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><a href="WizardGateway.dc.html" class="btn">Scan bus &amp; read memory</a><a href="WizardBus.dc.html" class="btn">Teach in HA senders</a><button class="btn">Reconnect</button><button class="btn">Remove …</button></div>
      </section>
      <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px">
        <div style="display:flex;align-items:center;gap:10px"><span class="chip ok">connected</span><h2 class="h3" style="flex:1">USB300 · gateway 1</h2><span class="chip grey">listens only</span></div>
        <dl style="display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:0;font-size:13px">
          <dt class="muted">Type</dt><dd style="margin:0">Radio transceiver (EnOcean USB300)</dd>
          <dt class="muted">Port</dt><dd class="mono" style="margin:0">/dev/ttyUSB1 · ESP3 · auto reconnect on</dd>
          <dt class="muted">Base ID</dt><dd class="mono" style="margin:0">FF-80-12-00 <span class="muted">(+00…+7F, 0 used)</span></dd>
          <dt class="muted">Traffic</dt><dd style="margin:0">7 telegrams / min · last 12 s ago</dd>
          <dt class="muted">Signal strength</dt><dd style="margin:0">−48 … −81 dBm · <a href="XCoverage.dc.html">coverage</a></dd>
        </dl>
        <div style="display:flex;gap:10px;align-items:center;padding:10px 12px;border-radius:10px;background:#f4f8fd;font-size:13px"><span style="flex:1">Could switch your wireless actuators as well – the FAM14 writes its addresses into them.</span><a href="WizardBusGateway.dc.html" class="btn">Set up</a></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn">Reconnect</button><button class="btn">Remove …</button></div>
      </section>
    </div>
    <section class="card" style="padding:16px 18px;display:flex;align-items:center;gap:14px">
      <div style="flex:1"><h2 class="h3">Which gateway sends?</h2><div class="muted" style="font-size:13px">Home Assistant switches each actuator through one gateway. Default for new devices:</div></div>
      <select style="font:inherit;font-size:14px;padding:8px 10px;border:1px solid #c9d2de;border-radius:8px"><option>FAM14 · bus</option><option>USB300</option></select>
      <button class="btn">Use for all devices …</button>
    </section>''', h=900)

# ------------------------------------------------------------------ telegrams
page('XTelegrams.dc.html', 'telegrams', 'Live telegrams', 'Everything the gateways receive and send – decoded where the device is known',
     '<button class="btn" onClick="{{togglePause}}">{{pauseLabel}}</button><button class="btn">Export CSV</button><button class="btn primary" onClick="{{toggleSend}}">Send telegram</button>',
     '''    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <input type="search" aria-label="Filter" placeholder="Address, device or EEP" style="font:inherit;font-size:13px;padding:8px 10px;border:1px solid #c9d2de;border-radius:8px;width:220px">
      <select aria-label="Gateway" style="font:inherit;font-size:13px;padding:7px 8px;border:1px solid #c9d2de;border-radius:8px"><option>All gateways</option><option>FAM14</option><option>USB300</option></select>
      <span class="chip info" style="padding:6px 10px">in + out</span><span class="chip grey" style="padding:6px 10px">RPS · 1BS · 4BS</span><span class="chip grey" style="padding:6px 10px">hide bus polling</span><span class="chip grey" style="padding:6px 10px">only unknown</span>
      <span class="muted" style="font-size:12px;margin-left:auto">{{status}}</span>
    </div>
    <sc-if value="{{send}}" hint-placeholder-val="{{false}}">
      <section class="card" style="padding:14px 16px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;align-items:end;border-color:#9fb4cf">
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px" class="muted">Gateway<select style="font:inherit;font-size:13px;padding:7px;border:1px solid #c9d2de;border-radius:6px"><option>FAM14</option></select></label>
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px" class="muted">Sender<input class="mono" value="FF-AA-80-01" style="padding:7px;border:1px solid #c9d2de;border-radius:6px"></label>
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px" class="muted">Profile<select style="font:inherit;font-size:13px;padding:7px;border:1px solid #c9d2de;border-radius:6px"><option>A5-38-08 switch on</option><option>A5-38-08 teach-in</option><option>H5-3F-7F up</option></select></label>
        <button class="btn primary">Send</button>
        <div class="mono" style="grid-column:1 / -1;background:#0f1a2a;color:#d6e4f5;border-radius:8px;padding:8px 10px">A5 5A 6B 07 01 00 00 09 FF AA 80 01 00 A6 <span style="color:#9fb4cf">· command 01 switch, DB0 09 data + on</span></div>
      </section>
    </sc-if>
    <section class="card" style="overflow-x:auto">
      <table style="width:100%;border-collapse:collapse">
        <thead><tr><th>Time</th><th>Gateway</th><th>Dir</th><th>Address</th><th>Device</th><th>Type</th><th>EEP</th><th>Decoded</th><th>dBm</th></tr></thead>
        <tbody>
          <tr><td class="mono">22:41:07.4</td><td>FAM14</td><td>in</td><td class="mono">FE-D7-1C-4B</td><td>Hallway entrance</td><td>RPS</td><td class="mono">F6-02-01</td><td>rocker A top pressed</td><td class="muted">–</td></tr>
          <tr><td class="mono">22:41:07.4</td><td>USB300</td><td>in</td><td class="mono">FE-D7-1C-4B</td><td>Hallway entrance</td><td>RPS</td><td class="mono">F6-02-01</td><td>rocker A top pressed</td><td>−62</td></tr>
          <tr><td class="mono">22:41:07.6</td><td>FAM14</td><td>in</td><td class="mono">00-00-00-03</td><td>Kitchen ceiling</td><td>RPS</td><td class="mono">M5-38-08</td><td>on</td><td class="muted">–</td></tr>
          <tr style="background:#f4f8fd"><td class="mono">22:41:02.1</td><td>FAM14</td><td>out</td><td class="mono">FF-AA-80-01</td><td>→ Floor lamp</td><td>4BS</td><td class="mono">A5-38-08</td><td>switch on</td><td class="muted">–</td></tr>
          <tr><td class="mono">22:40:55.0</td><td>USB300</td><td>in</td><td class="mono">05-1A-2B-3C</td><td>Living room climate</td><td>4BS</td><td class="mono">A5-04-02</td><td>21.6 °C · 44.8 %</td><td>−71</td></tr>
          <tr style="background:#fff8ec"><td class="mono">22:40:41.9</td><td>USB300</td><td>in</td><td class="mono">FE-DB-0A-1B</td><td><a href="SensorPicker.dc.html">unknown – identify</a></td><td>RPS</td><td class="muted">?</td><td class="muted">0x30</td><td>−84</td></tr>
          <tr><td class="mono">22:40:30.2</td><td>FAM14</td><td>in</td><td class="mono">00-00-10-03</td><td>Front door</td><td>1BS</td><td class="mono">D5-00-01</td><td>closed</td><td class="muted">–</td></tr>
        </tbody>
      </table>
    </section>
    <p class="muted" style="font-size:12px;margin:0">Click a row for the byte-by-byte breakdown. Recording to file and InfluxDB: <a href="XSettings.dc.html">Settings → Telegram recording</a>.</p>''',
     '''  constructor(p){ super(p); this.state = { paused: false, send: false }; }
  renderVals() {
    return { pauseLabel: this.state.paused ? '▶ Resume' : '❚❚ Pause', status: this.state.paused ? 'paused – 12 new telegrams waiting' : 'live · 38 / min',
      togglePause: () => this.setState({ paused: !this.state.paused }), send: this.state.send, toggleSend: () => this.setState({ send: !this.state.send }) };
  }''', h=900)

# ------------------------------------------------------------------ coverage
page('XCoverage.dc.html', 'coverage', 'Radio coverage', 'How well each gateway hears each device – and what only arrives through a repeater',
     '<button class="btn" onClick="{{toggleWalk}}">{{walkLabel}}</button>',
     '''    <div role="tablist" aria-label="View" style="display:flex;border:1px solid #c9d2de;border-radius:9px;padding:3px;gap:3px;align-self:flex-start;background:#fff">
      <button role="tab" aria-selected="{{isLinks}}" onClick="{{toLinks}}" class="btn" style="{{tabL}}">Per device</button>
      <button role="tab" aria-selected="{{isCompare}}" onClick="{{toCompare}}" class="btn" style="{{tabC}}">One telegram, all gateways</button>
    </div>
    <sc-if value="{{walk}}" hint-placeholder-val="{{false}}">
      <section class="card" style="padding:14px 16px;display:flex;align-items:center;gap:14px;border-color:#9fb4cf;background:#f4f8fd">
        <div style="flex:1"><b>Walk test running</b> <span class="muted">– press buttons where you stand; the reading follows within seconds.</span></div>
        <span class="mono">FT55 → USB300: −66 dBm</span><button class="btn primary">Save this spot</button>
      </section>
    </sc-if>
    <sc-if value="{{isLinks}}" hint-placeholder-val="{{true}}">
      <section class="card" style="overflow-x:auto">
        <table style="width:100%;border-collapse:collapse">
          <thead><tr><th>Device</th><th>Address</th><th>USB300 (ESP3)</th><th>FAM14 (ESP2)</th><th>Via repeater</th><th>Verdict</th></tr></thead>
          <tbody>
            <tr><td>Hallway entrance</td><td class="mono">FE-D7-1C-4B</td><td><span class="mono">−62 dBm</span> <span class="chip ok">good</span></td><td>heard · no dBm</td><td>0 %</td><td><span class="chip ok">solid</span></td></tr>
            <tr><td>Living room climate</td><td class="mono">05-1A-2B-3C</td><td><span class="mono">−71 dBm</span> <span class="chip ok">ok</span></td><td>heard</td><td>0 %</td><td><span class="chip ok">solid</span></td></tr>
            <tr><td>Floor lamp</td><td class="mono">05-12-9A-10</td><td><span class="mono">−79 dBm</span> <span class="chip warn">weak</span></td><td>heard</td><td>12 %</td><td><span class="chip warn">little reserve</span></td></tr>
            <tr><td>Garden contact</td><td class="mono">FE-DB-0A-1B</td><td><span class="mono">−88 dBm</span> <span class="chip bad">critical</span></td><td>not heard</td><td>64 %</td><td><span class="chip bad">mostly repeated</span></td></tr>
          </tbody>
        </table>
      </section>
      <p class="muted" style="font-size:12px;margin:0">Signal strength comes only from ESP3 gateways (USB300, FAM-USB, LAN). For the FAM14 the page shows whether it heard the telegram and if it came through a repeater.</p>
    </sc-if>
    <sc-if value="{{isCompare}}" hint-placeholder-val="{{false}}">
      <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px">
        <div style="display:flex;gap:10px;align-items:center"><b style="flex:1">22:41:07.4 · Hallway entrance · rocker A top</b><label class="muted" style="font-size:12px">window <select style="font:inherit;font-size:12px"><option>50 ms</option><option>250 ms</option><option>1 s</option></select></label></div>
        <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px">
          <div class="card" style="padding:12px"><b>USB300</b> <span class="chip ok">heard</span><div class="mono" style="margin-top:6px">55 00 07 07 01 7A F6 30 FE D7 1C 4B 30 …</div><div class="muted" style="font-size:12px;margin-top:4px">−62 dBm · direct</div></div>
          <div class="card" style="padding:12px"><b>FAM14</b> <span class="chip ok">heard</span><div class="mono" style="margin-top:6px">A5 5A 0B 05 30 00 00 00 FE D7 1C 4B 30 AC</div><div class="muted" style="font-size:12px;margin-top:4px">no dBm (ESP2) · direct · same content ✓</div></div>
        </div>
      </section>
    </sc-if>''',
     '''  constructor(p){ super(p); this.state = { tab: 'links', walk: false }; }
  renderVals() {
    const l = this.state.tab === 'links', on = 'border:0;background:#1d5aa6;color:#fff', off = 'border:0';
    return { isLinks: l, isCompare: !l, tabL: l ? on : off, tabC: l ? off : on,
      toLinks: () => this.setState({ tab: 'links' }), toCompare: () => this.setState({ tab: 'compare' }),
      walk: this.state.walk, walkLabel: this.state.walk ? 'Stop walk test' : 'Start walk test', toggleWalk: () => this.setState({ walk: !this.state.walk }) };
  }''', h=820)

# ------------------------------------------------------------------ statistics
page('XStatistics.dc.html', 'statistics', 'Statistics', 'Telegrams per address – who talks how often, and what Home Assistant makes of it',
     '<select style="font:inherit;font-size:13px;padding:7px 8px;border:1px solid #c9d2de;border-radius:8px"><option>Last 24 h</option><option>Since start</option></select><button class="btn">Export CSV</button>',
     '''    <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500">54 210</div><div class="muted" style="font-size:13px">telegrams in 24 h</div></div>
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500">37</div><div class="muted" style="font-size:13px">addresses heard</div></div>
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500">2</div><div class="muted" style="font-size:13px">configured, never reported</div></div>
      <div class="card" style="padding:14px 16px"><div style="font-size:24px;font-weight:500">0</div><div class="muted" style="font-size:13px">decode errors</div></div>
    </div>
    <section class="card" style="overflow-x:auto">
      <table style="width:100%;border-collapse:collapse">
        <thead><tr><th>Address</th><th>Device</th><th>EEP</th><th>Telegrams</th><th>Per hour</th><th>Last seen</th><th>Entities</th><th></th></tr></thead>
        <tbody>
          <tr><td class="mono">00-00-00-03</td><td>Kitchen ceiling (FSR14-4x)</td><td class="mono">M5-38-08</td><td>412</td><td>17</td><td>4 s</td><td>light.kitchen_ceiling</td><td></td></tr>
          <tr><td class="mono">05-1A-2B-3C</td><td>Living room climate (FLGTF)</td><td class="mono">A5-04-02</td><td>288</td><td>12</td><td>40 s</td><td>2 sensors</td><td></td></tr>
          <tr><td class="mono">FE-D7-1C-4B</td><td>Hallway entrance (FT55)</td><td class="mono">F6-02-01</td><td>96</td><td>4</td><td>2 min</td><td>binary_sensor.hallway_entrance</td><td></td></tr>
          <tr><td class="mono">00-00-00-08</td><td>Shutter south (FSB14)</td><td class="mono">G5-3F-7F</td><td>22</td><td>1</td><td>1 h</td><td>cover.shutter_south</td><td></td></tr>
          <tr style="background:#fff8ec"><td class="mono">FE-DB-0A-1B</td><td class="muted">not configured</td><td class="muted">?</td><td>31</td><td>1</td><td>3 min</td><td>–</td><td><a href="SensorPicker.dc.html" class="btn">Identify</a></td></tr>
          <tr style="background:#fde8e6"><td class="mono">05-12-9A-10</td><td>Floor lamp (FSR61NP)</td><td class="mono">M5-38-08</td><td>0</td><td>0</td><td>never</td><td>light.floor_lamp</td><td><a href="WizardActuator.dc.html" class="btn">Teach in</a></td></tr>
        </tbody>
      </table>
    </section>''', h=780)

# ------------------------------------------------------------------ logs
page('XLogs.dc.html', 'logs', 'Logs', 'What the integration writes – and how much of it, without leaving the web UI',
     '<button class="btn">Copy for a GitHub issue</button><button class="btn">Download</button>',
     '''    <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start">
      <section class="card" style="flex:0 1 320px;padding:16px 18px;display:flex;flex-direction:column;gap:10px">
        <h2 class="h3">Log levels</h2>
        <p class="muted" style="margin:0;font-size:12px">Take effect immediately and are remembered. “inherit” gives control back to Home Assistant.</p>
        <sc-for list="{{levels}}" as="l" hint-placeholder-count="7">
          <label style="display:flex;align-items:center;gap:8px;font-size:13px"><span style="flex:1">{{l.n}}</span><select style="font:inherit;font-size:12px;padding:4px 6px;border:1px solid #c9d2de;border-radius:6px"><option>{{l.v}}</option><option>inherit</option><option>debug</option><option>info</option><option>warning</option><option>error</option></select></label>
        </sc-for>
      </section>
      <section class="card" style="flex:999 1 520px;min-width:0;display:flex;flex-direction:column">
        <div style="display:flex;gap:8px;align-items:center;padding:12px 14px;border-bottom:1px solid #e3e8ee">
          <input type="search" aria-label="Search log" placeholder="Search, e.g. 00-00-00-08 or scan" style="font:inherit;font-size:13px;padding:7px 10px;border:1px solid #c9d2de;border-radius:8px;flex:1">
          <span class="chip bad" style="padding:5px 10px">2 errors</span><span class="chip warn" style="padding:5px 10px">5 warnings</span><span class="chip grey" style="padding:5px 10px">418 info</span>
        </div>
        <div class="mono" style="font-size:12px;line-height:1.75;padding:10px 14px;overflow-x:auto;white-space:nowrap">
          <div><span class="muted">22:41:02</span> <span class="chip info">INFO</span> Send A5-38-08 switch on from FF-AA-80-01 via FAM14</div>
          <div style="background:#fde8e6"><span class="muted">22:38:15</span> <span class="chip bad">ERROR</span> Memory request to 00-00-00-0C timed out after 3 attempts</div>
          <div><span class="muted">22:38:10</span> <span class="chip info">INFO</span> Bus scan of gateway 0: position 12 / 16</div>
          <div style="background:#fff8ec"><span class="muted">22:31:47</span> <span class="chip warn">WARN</span> Unknown device FE-DB-0A-1B sent RPS 0x30</div>
          <div><span class="muted">22:30:00</span> <span class="chip info">INFO</span> Plug &amp; play: no new gateway on 3 ports</div>
          <div style="background:#fde8e6"><span class="muted">21:12:03</span> <span class="chip bad">ERROR</span> /dev/ttyUSB1 disconnected – reconnecting in 10 s</div>
          <div><span class="muted">21:12:13</span> <span class="chip info">INFO</span> USB300 reconnected, base ID FF-80-12-00</div>
        </div>
      </section>
    </div>''',
     '''  renderVals() {
    return { levels: [['Integration', 'info'], ['Incoming telegrams', 'inherit'], ['Outgoing commands', 'info'], ['Unknown devices', 'warning'], ['Bus messages', 'inherit'], ['Bus polling', 'warning'], ['Decode errors', 'warning']].map(([n, v]) => ({ n, v })) };
  }''', h=760)

# ------------------------------------------------------------------ tests
page('XTests.dc.html', 'tests', 'Device tests', 'Functional tests against the real hardware – link reliability and real cover travel times',
     '',
     '''    <section class="card" style="padding:12px 16px;display:flex;gap:10px;align-items:center;border-color:#f0b35a;background:#fff8ec;font-size:13px">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#b25e00" stroke-width="2" aria-hidden="true"><path d="M12 9v4M12 17h.01M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/></svg>
      <span>These tests switch lights and move shutters for real. Make sure nobody is in the way.</span>
    </section>
    <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px">
      <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px">
        <h2 class="h3">Link reliability</h2>
        <p class="muted" style="margin:0;font-size:13px">One gateway sends a burst of telegrams, the other must receive every single one.</p>
        <div style="display:flex;gap:10px;flex-wrap:wrap;font-size:13px;align-items:center">From <select style="font:inherit;font-size:13px;padding:5px"><option>FAM14</option></select> to <select style="font:inherit;font-size:13px;padding:5px"><option>USB300</option></select> <input type="number" value="200" aria-label="Count" style="width:70px;font:inherit;font-size:13px;padding:5px"> telegrams</div>
        <button class="btn primary" onClick="{{runBurst}}" style="align-self:flex-start">Run test</button>
        <sc-if value="{{burstDone}}" hint-placeholder-val="{{false}}"><div style="display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:10px;background:#e9f6ec;font-size:14px"><b>200 / 200 received</b><span class="muted">100 % · median 38 ms</span></div></sc-if>
      </section>
      <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px">
        <h2 class="h3">Cover travel times</h2>
        <p class="muted" style="margin:0;font-size:13px">Drives each cover fully down and up and measures the real times – better than the 25 s default.</p>
        <table style="border-collapse:collapse;width:100%"><thead><tr><th>Cover</th><th>Configured</th><th>Measured</th><th></th></tr></thead><tbody>
          <tr><td>Shutter south</td><td>25 s / 25 s</td><td>{{m1}}</td><td>{{a1}}</td></tr>
          <tr><td>Shutter west</td><td>25 s / 25 s</td><td>{{m2}}</td><td>{{a2}}</td></tr>
        </tbody></table>
        <div style="display:flex;gap:8px"><button class="btn primary" onClick="{{runCover}}">Measure both</button><sc-if value="{{coverDone}}" hint-placeholder-val="{{false}}"><button class="btn">Apply measured times</button></sc-if></div>
      </section>
    </div>''',
     '''  constructor(p){ super(p); this.state = { burst: false, cover: false }; }
  renderVals() {
    const c = this.state.cover;
    return { burstDone: this.state.burst, runBurst: () => this.setState({ burst: true }), coverDone: c, runCover: () => this.setState({ cover: true }),
      m1: c ? '44.8 s / 48.5 s' : '–', m2: c ? '39.2 s / 42.0 s' : '–', a1: c ? 'differs' : '', a2: c ? 'differs' : '' };
  }''', h=700)

# ------------------------------------------------------------------ simulation
page('XSimulation.dc.html', 'simulation', 'Simulation', 'Gateways and devices without hardware – Home Assistant cannot tell them from real ones',
     '<button class="btn primary">+ Simulated gateway</button>',
     '''    <section class="card" style="padding:12px 16px;display:flex;gap:10px;align-items:center;border-color:#9fb4cf;background:#f4f8fd;font-size:13px">
      <span class="chip info">simulation</span><span style="flex:1">Everything on this page is virtual. Entities, telegram log and statistics treat it like real hardware – ideal for testing automations.</span>
    </section>
    <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start">
      <section class="card" style="flex:0 1 280px;padding:14px 16px;display:flex;flex-direction:column;gap:8px">
        <h2 class="h3">Simulated gateways</h2>
        <div class="card" style="padding:10px 12px;border:2px solid #1d5aa6;background:#f4f8fd"><b>Sim LAN</b><div class="muted mono">FF-D0-00-00 · 3 devices</div></div>
        <div class="card" style="padding:10px 12px"><b>Sim FAM14</b><div class="muted mono">FF-D1-00-00 · 2 devices</div></div>
      </section>
      <section class="card" style="flex:999 1 560px;min-width:0;overflow-x:auto">
        <table style="width:100%;border-collapse:collapse">
          <thead><tr><th>Device</th><th>EEP</th><th>Values to send</th><th>Actions</th></tr></thead>
          <tbody>
            <tr><td><b>Sim climate</b><div class="muted mono">FF-D0-00-01</div></td><td class="mono">A5-04-02</td><td style="font-size:12px">temperature <input value="21.5" style="width:52px"> °C · humidity <input value="45" style="width:44px"> %</td><td><button class="btn">Send values</button> <button class="btn">Profile teach-in (4BS)</button></td></tr>
            <tr><td><b>Sim button</b><div class="muted mono">FF-D0-00-02</div></td><td class="mono">F6-02-01</td><td style="font-size:12px">rocker <select><option>A top</option><option>A bottom</option><option>B top</option></select></td><td><button class="btn">Press</button> <button class="btn">Release</button></td></tr>
            <tr><td><b>Sim light</b><div class="muted mono">FF-D0-00-03</div></td><td class="mono">M5-38-08</td><td style="font-size:12px">state: on · learns 1 sender</td><td><button class="btn">+ Teach in a sender</button> <button class="btn">ELTAKO teach-in</button></td></tr>
          </tbody>
        </table>
      </section>
    </div>''', h=700)

# ------------------------------------------------------------------ settings
SET_GROUPS = [
    ('general', 'General', [('Fast status change', 'Show a new state at once, without waiting for the actuator’s answer.', 'switch', False, 'default'),
                            ('Show device ID in device name', 'Adds the EnOcean address to names – handy while setting up.', 'switch', True, 'web UI')]),
    ('pnp', 'Plug & play', [('Plug & play enabled', 'Looks for new gateways and adds identified devices.', 'switch', False, 'default'),
                            ('Check every', 'Minutes between checks of the serial ports (0 = only at start).', '1440 min', None, 'default')]),
    ('ui', 'Web UI', [('Show in sidebar', 'The web UI stays reachable under /eltako when hidden.', 'switch', True, 'web UI'),
                      ('Menu position', 'Navigation of the expert view: on the left side or as tabs at the top.', 'seg', None, 'web UI'),
                      ('Test page enabled', 'Shows “Device tests” in the navigation.', 'switch', True, 'default')]),
    ('rec', 'Telegram recording', [('Record EnOcean telegrams', 'Writes every telegram into a rotating log file.', 'switch', True, 'yaml'),
                                   ('Log file', 'Path inside the Home Assistant config folder.', 'eltako_telegrams.log', None, 'default'),
                                   ('Max. file size', 'Before the file is rotated.', '10 MB', None, 'default'),
                                   ('Decode telegrams of known devices', 'Adds the meaning (e.g. 21.6 °C) to each line.', 'switch', True, 'default')]),
    ('ts', 'Time series (InfluxDB / Grafana)', [('Export telegrams to InfluxDB', 'For long-term analysis with the included Grafana dashboards.', 'switch', False, 'default'),
                                               ('InfluxDB URL', '', 'http://influxdb:8086', None, 'default'),
                                               ('API token', 'Stored encrypted, never shown again.', '••••••••', None, 'web UI')]),
    ('log', 'Log levels', [('Log level of the integration', 'Also on the Logs page.', 'info', None, 'web UI')]),
]


GROUP_HELP = {'general': 'Behaviour of the integration and its entities.', 'pnp': 'Detects plugged-in gateways, reads their bus and adds identified devices.',
              'ui': 'This user interface.', 'rec': 'Live view, statistics and the telegram log file.', 'ts': 'Long-term storage of telegrams for analysis.',
              'log': 'How much the integration writes – details on the Logs page.'}


def settings_body():
    nav = ''.join(f'<a href="#{g}" style="display:block;padding:7px 10px;border-radius:8px;text-decoration:none;font-size:13px;color:#22303f">{l}</a>' for g, l, _ in SET_GROUPS)
    secs = []
    for g, label, items in SET_GROUPS:
        rows = []
        for name, help_, kind, val, src in items:
            if kind == 'seg':
                ctrl = ('<div style="display:flex;align-items:center;gap:10px"><div role="radiogroup" aria-label="Menu position" style="display:flex;border:1px solid #c9d2de;border-radius:8px;padding:2px;gap:2px">'
                        '<button role="radio" aria-checked="{{navSide}}" onClick="{{setSide}}" style="{{sideStyle}}">Side</button>'
                        '<button role="radio" aria-checked="{{navTop}}" onClick="{{setTop}}" style="{{topStyle}}">Top</button></div>'
                        '<svg width="64" height="40" viewBox="0 0 64 40" role="img" aria-label="{{navPreviewLabel}}"><rect x="1" y="1" width="62" height="38" rx="4" fill="#fff" stroke="#9aa8b8"/>'
                        '<rect x="{{pvX}}" y="{{pvY}}" width="{{pvW}}" height="{{pvH}}" rx="2" fill="#1d5aa6" opacity=".85"/></svg></div>')
            elif kind == 'switch':
                ctrl = (f'<span role="switch" aria-checked="{str(val).lower()}" aria-label="{name}" style="width:40px;height:22px;border-radius:11px;display:inline-flex;align-items:center;padding:2px;box-sizing:border-box;'
                        + ('background:#1d5aa6;justify-content:flex-end' if val else 'background:#c9d2de;justify-content:flex-start') + '"><span style="width:18px;height:18px;border-radius:50%;background:#fff"></span></span>')
            else:
                ctrl = f'<input aria-label="{name}" value="{kind}" style="font:inherit;font-size:13px;padding:6px 8px;border:1px solid #c9d2de;border-radius:6px;width:190px">'
            badge = {'default': 'grey', 'yaml': 'warn', 'web UI': 'info'}[src]
            reset = '<button class="btn" style="min-height:26px;padding:2px 8px;font-size:12px">reset</button>' if src == 'web UI' else ''
            rows.append(f'''          <div style="display:flex;align-items:center;gap:14px;padding:10px 0;border-top:1px solid #eef1f5">
            <div style="flex:1"><div style="font-size:14px;font-weight:500">{name}</div><div class="muted" style="font-size:12px">{help_}</div></div>
            <span class="chip {badge}">{src}</span>{reset}{ctrl}
          </div>''')
        secs.append(f'''        <section id="{g}" class="card" style="padding:14px 18px">
          <h2 class="h3">{label}</h2><div class="muted" style="font-size:12px;margin:2px 0 4px">{GROUP_HELP[g]}</div>
{chr(10).join(rows)}
        </section>''')
    return f'''    <p style="margin:0;font-size:13px"><b>These values are live.</b> Changing one here stores an override which wins over <span class="mono">configuration.yaml</span>, so the integration can be configured without writing yaml.</p>
    <div style="display:flex;gap:10px;align-items:center;font-size:12px" class="muted">Where a value comes from: <span class="chip grey">default</span><span class="chip warn">yaml</span><span class="chip info">web UI</span> – web UI wins over configuration.yaml; “reset” goes back.</div>
    <div style="display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap">
      <nav aria-label="Setting groups" class="card" style="flex:0 1 220px;padding:8px;position:sticky;top:12px">{nav}</nav>
      <div style="flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:12px">
{chr(10).join(secs)}
      </div>
    </div>'''


page('XSettings.dc.html', 'settings', 'Settings', 'General settings of the integration – they override configuration.yaml',
     '<input type="search" aria-label="Search settings" placeholder="Search settings" style="font:inherit;font-size:13px;padding:8px 10px;border:1px solid #c9d2de;border-radius:8px;width:200px"><button class="btn">Export configuration</button>',
     settings_body(),
     '''  constructor(p){ super(p); this.state = { nav: 'side' }; }
  renderVals() {
    const side = this.state.nav === 'side', on = 'font:inherit;font-size:13px;border:0;border-radius:6px;padding:5px 12px;cursor:pointer;background:#1d5aa6;color:#fff', off = 'font:inherit;font-size:13px;border:0;border-radius:6px;padding:5px 12px;cursor:pointer;background:#fff;color:#22303f';
    return { navSide: side, navTop: !side, sideStyle: side ? on : off, topStyle: side ? off : on,
      setSide: () => this.setState({ nav: 'side' }), setTop: () => this.setState({ nav: 'top' }),
      navPreviewLabel: side ? 'Preview: menu on the left side' : 'Preview: menu as tabs at the top',
      pvX: side ? 4 : 4, pvY: side ? 4 : 4, pvW: side ? 14 : 56, pvH: side ? 32 : 8 };
  }''', h=1560)

exec(open('/home/claude/gen/help_about.py').read())
exec(open('/home/claude/gen/diag_pages.py').read())
exec(open('/home/claude/gen/sim_send.py').read())
exec(open('/home/claude/gen/settings_import.py').read())
exec(open('/home/claude/gen/buses_ui.py').read())

for file, params in PAGES:
    with open(os.path.join(OUT, file), 'w') as fh:
        fh.write(HEAD.format(**params))
    print(file, len(HEAD.format(**params)))

exec(open('/home/claude/gen/simple_pages.py').read())
