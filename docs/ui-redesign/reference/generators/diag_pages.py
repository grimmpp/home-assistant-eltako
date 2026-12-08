# Buses & radio, live telegrams, radio reception, reception, statistics, tests.
# Exec'd from pages.py after the base PAGES are defined; it replaces their entries.

def esp2(h, org, data, sender, status):
    b = [h, org] + data + sender + [status]
    return 'A5 5A ' + ' '.join('%02X' % x for x in b + [sum(b) % 256])

def _drop(file):
    for i, (f, _) in enumerate(PAGES):
        if f == file:
            del PAGES[i]
            return

for _f in ['XGateways.dc.html', 'XTelegrams.dc.html', 'XCoverage.dc.html', 'XStatistics.dc.html', 'XTests.dc.html']:
    _drop(_f)

SEL = 'font:inherit;font-size:13px;padding:7px 8px;border:1px solid #c9d2de;border-radius:8px;background:#fff'
INP = 'font:inherit;font-size:13px;padding:8px 10px;border:1px solid #c9d2de;border-radius:8px'
PILL = 'font-size:12px;border-radius:999px;padding:4px 10px;border:1px solid #dce2ea;background:#fff;white-space:nowrap'
KPI = lambda v, l, tone='', note='': (f'<div class="card" style="padding:12px 14px;{"border-left:4px solid #2e8540;" if tone=="good" else ("border-left:4px solid #e09a2b;" if tone=="warn" else "")}">'
                                     f'<div class="muted" style="font-size:12px">{l}</div><div style="font-size:22px;font-weight:500;margin-top:2px">{v}</div>'
                                     + (f'<div class="muted" style="font-size:11.5px;margin-top:2px">{note}</div>' if note else '') + '</div>')
CARDS = lambda *c: '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px">' + ''.join(c) + '</div>'
H = lambda t, hint='': f'<h2 class="h3" style="margin:6px 0 0">{t}' + (f' <span class="muted" style="font-size:12px;font-weight:400">{hint}</span>' if hint else '') + '</h2>'
HINT = lambda t: f'<span class="muted" style="display:block;font-size:11.5px">{t}</span>'
TAG = lambda t, cls='grey': f'<span class="chip {cls}">{t}</span>'
UNK = '<span class="chip warn">unknown</span>'

# ======================================================================= buses & radio
SIG_OK = '<span style="width:8px;height:8px;border-radius:50%;background:#2e8540;display:inline-block" title="Home Assistant sender taught in"></span>'
SIG_NO = '<span style="width:8px;height:8px;border-radius:50%;background:#e09a2b;display:inline-block" title="Home Assistant sender missing"></span>'

MODULES = [  # key, positions, product, width, names, sender ok
    ('m1', 'FAM', 'FAM14', 1, 'Gateway 0 · bus master', None),
    ('m3', '3–6', 'FSR14-4x', 2, 'Kitchen ceiling · Dining · Terrace · Spare', True),
    ('m7', '7', 'FUD14', 1, 'Living room dimmer', True),
    ('m8', '8–9', 'FSB14', 1, 'Shutter south · Shutter west', True),
    ('m10', '10–13', 'F4HK14', 2, 'Heating kitchen · living · bath · hall', False),
    ('m14', '14–15', 'FSR14-2x', 1, 'Garden · Garage', True),
    ('mgw', '16', 'FGW14-USB', 1, 'Gateway 2 · bus member', None),
    ('mts', '10-01…0A', 'FTS14EM', 2, 'Front door · 9 inputs', None),
]

def module_tile(k, pos, prod, w, names, ok):
    dot = '' if ok is None else (SIG_OK if ok else SIG_NO)
    return (f'<button onClick="{{{{sel_{k}}}}}" style="{{{{st_{k}}}}};flex:{w} 1 0;min-width:{70*w}px;text-align:left;font:inherit;cursor:pointer;border-radius:8px;padding:8px 9px;display:flex;flex-direction:column;gap:3px">'
            f'<span style="display:flex;align-items:center;gap:6px;font-size:11px" class="muted"><span class="mono" style="font-size:11px">{pos}</span><span style="margin-left:auto">{dot}</span></span>'
            f'<b style="font-size:13px">{prod}</b><span class="muted" style="font-size:11.5px;line-height:1.3">{names}</span></button>')

RAIL = ''.join(module_tile(*m) for m in MODULES)

GW_CARD = lambda k, name, role, line2, chips: (
    f'<button onClick="{{{{gw_{k}}}}}" style="{{{{gst_{k}}}}};font:inherit;text-align:left;cursor:pointer;border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:4px;min-width:0">'
    f'<span style="display:flex;align-items:center;gap:8px"><span class="chip ok">connected</span><b style="font-size:14px">{name}</b></span>'
    f'<span style="font-size:12.5px">{role}</span><span class="muted mono" style="font-size:11.5px">{line2}</span>'
    f'<span style="display:flex;gap:4px;flex-wrap:wrap">{chips}</span></button>')

TOPO_SVG = '''<svg viewBox="0 0 980 190" role="img" aria-label="Home Assistant reaches bus 1 through two gateways and the wireless devices through two radio receivers" style="width:100%;height:auto;display:block">
          <defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#8a97a8"/></marker></defs>
          <rect x="16" y="70" width="150" height="50" rx="10" fill="#e6eef8" stroke="#1d5aa6"/><text x="91" y="100" text-anchor="middle" font-size="14" font-weight="500" fill="#1d5aa6">Home Assistant</text>
          <g fill="none" stroke="#8a97a8" stroke-width="1.25"><path d="M166 85 H230 V40 H282" marker-end="url(#ar)"/><path d="M166 95 H282" marker-end="url(#ar)"/><path d="M166 105 H230 V150 H282" marker-end="url(#ar)"/></g>
          <text x="236" y="32" font-size="11" fill="#5b6878">USB</text><text x="236" y="90" font-size="11" fill="#5b6878">USB</text><text x="236" y="166" font-size="11" fill="#5b6878">USB</text>
          <rect x="284" y="20" width="170" height="40" rx="8" fill="#fff" stroke="#9aa6b5"/><text x="369" y="38" text-anchor="middle" font-size="13" font-weight="500" fill="#1f2a37">FAM14</text><text x="369" y="52" text-anchor="middle" font-size="11" fill="#5b6878">bus + radio · ESP2</text>
          <rect x="284" y="75" width="170" height="40" rx="8" fill="#fff" stroke="#9aa6b5"/><text x="369" y="93" text-anchor="middle" font-size="13" font-weight="500" fill="#1f2a37">FGW14-USB</text><text x="369" y="107" text-anchor="middle" font-size="11" fill="#5b6878">bus only · ESP2</text>
          <rect x="284" y="130" width="170" height="40" rx="8" fill="#fff" stroke="#9aa6b5"/><text x="369" y="148" text-anchor="middle" font-size="13" font-weight="500" fill="#1f2a37">USB300</text><text x="369" y="162" text-anchor="middle" font-size="11" fill="#5b6878">radio only · ESP3 · dBm</text>
          <path d="M454 40 H520 V95 M454 95 H520" fill="none" stroke="#1d5aa6" stroke-width="3"/>
          <rect x="520" y="70" width="210" height="50" rx="10" fill="#1d5aa6" fill-opacity=".1" stroke="#1d5aa6" stroke-width="2"/><text x="625" y="92" text-anchor="middle" font-size="14" font-weight="500" fill="#1f2a37">Bus 1 · RS485</text><text x="625" y="109" text-anchor="middle" font-size="11.5" fill="#384656">6 actuators · 22 channels</text>
          <g fill="none" stroke="#7a5bbf" stroke-width="1.4" stroke-dasharray="4 4"><path d="M454 30 C600 0 760 10 800 60"/><path d="M454 150 C600 185 760 175 800 130"/></g>
          <rect x="800" y="60" width="164" height="70" rx="34" fill="#7a5bbf" fill-opacity=".08" stroke="#7a5bbf"/><text x="882" y="90" text-anchor="middle" font-size="14" font-weight="500" fill="#1f2a37">Wireless</text><text x="882" y="107" text-anchor="middle" font-size="11.5" fill="#384656">9 devices · 868 MHz</text>
          <text x="610" y="22" font-size="11" fill="#7a5bbf">radio</text><text x="610" y="182" font-size="11" fill="#7a5bbf">radio</text>
        </svg>'''

BUS_BODY = f'''    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <div role="tablist" aria-label="View" style="display:flex;border:1px solid #c9d2de;border-radius:9px;padding:3px;gap:3px;background:#fff">
        <button role="tab" onClick="{{{{toMap}}}}" class="btn" style="{{{{tabMap}}}}">Map</button>
        <button role="tab" onClick="{{{{toList}}}}" class="btn" style="{{{{tabList}}}}">All devices as a list</button>
      </div>
      <input type="search" aria-label="Filter" placeholder="Device, product, address" style="{INP};width:220px">
      <span class="muted" style="font-size:12px;margin-left:auto">● HA sender taught in &nbsp; <span style="color:#e09a2b">●</span> sender missing</span>
    </div>
    {CARDS(KPI('2', 'buses', '', 'bus 1 with 2 gateways · bus 2 imported'), KPI('6 · 22', 'bus actuators · channels', '', 'positions 1–15 + FTS14EM'), KPI('9', 'wireless devices', '', '3 actuators · 6 senders'), KPI('3/4', 'gateways connected', 'warn', 'FAM14 (Id: 4) not connected · + 3 simulated'), KPI('16', 'heard, not set up', 'warn', '<a href="XStatistics.dc.html">statistics</a>'))}
    <sc-if value="{{{{isMap}}}}" hint-placeholder-val="{{{{true}}}}">
      <section class="card" style="padding:12px 16px">
        {TOPO_SVG}
      </section>
      <div style="display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap">
        <div style="flex:999 1 640px;min-width:0;display:flex;flex-direction:column;gap:16px">
          <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px;border-left:4px solid #1d5aa6">
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h2 class="h3">Bus 1 · distribution board</h2><span class="chip info">RS485 · series 14</span><span class="muted" style="font-size:12px">read 2 min ago</span>
              <span style="margin-left:auto;display:flex;gap:8px"><a href="WizardGateway.dc.html" class="btn">Scan bus &amp; read memories</a><a href="WizardBus.dc.html" class="btn">Teach in HA senders</a></span></div>
            <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">GATEWAYS ON THIS BUS</div>
            <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">
              {GW_CARD('fam', 'EnOcean Gateway - fam14 (Id: 0)', 'Bus master · receives radio · writes actuator memories', '/dev/ttyAMA10 · ESP2 · FF-AA-80-00', TAG('sends for 18 devices', 'info') + TAG('radio receiver'))}
              {GW_CARD('fgw', 'FGW14-USB - fgw14usb (Id: 2)', 'Sends and receives on the bus · no radio · cannot program', '/dev/ttyUSB0 · ESP2 · bus_gateway_id 0 → base ID FF-AA-80-00', TAG('same bus as gateway 0') + TAG('bus position 16'))}
            </div>
            <div style="display:flex;gap:10px;align-items:center;padding:9px 12px;border-radius:10px;background:#f4f8fd;font-size:13px"><span style="flex:1">Both gateways see every telegram of this bus – the telegram list shows them twice, Home Assistant counts them once. Commands go out through</span><select style="{SEL}"><option>FAM14 (gateway 0)</option><option>FGW14-USB (gateway 2)</option></select></div>
            <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">DEVICES ON THE BUS – BY POSITION</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;background:repeating-linear-gradient(0deg,#eef1f5 0 6px,#e6eaf0 6px 12px);padding:8px;border-radius:10px;border:1px solid #dce2ea">
              {RAIL}
            </div>
            <div class="muted" style="font-size:12px">Click a module for its channels. Positions come from the bus scan; the FTS14EM reports with its own addresses 00-00-10-01…0A.</div>
          </section>

          <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px;border-left:4px solid #7a5bbf">
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h2 class="h3">Wireless · decentralized</h2><span class="chip" style="background:#f0ebfa;color:#5b3fa3">868 MHz radio</span>
              <span class="muted" style="font-size:12px">heard by FAM14 (no dBm) and USB300 (dBm) · the FGW14-USB has no radio</span>
              <a href="XReception.dc.html" class="btn" style="margin-left:auto">Measure reception</a></div>
            <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">ACTUATORS HOME ASSISTANT SWITCHES BY RADIO</div>
            <table style="width:100%;border-collapse:collapse">
              <thead><tr><th>Device</th><th>Product</th><th>Address</th><th>Switched through</th><th>Sender</th><th>Teach-in</th><th>Best reception</th></tr></thead>
              <tbody>
                <tr><td>Floor lamp</td><td>FSR61NP</td><td class="mono">05-12-9A-10</td><td>USB300</td><td class="mono">FF-80-12-10</td><td><a href="WizardActuator.dc.html" class="chip warn" style="text-decoration:none">missing – teach in</a></td><td><span class="mono">−79 dBm</span> <span class="chip warn">weak</span></td></tr>
                <tr><td>Bedroom dimmer</td><td>FUD61NPN</td><td class="mono">05-12-9A-22</td><td>USB300</td><td class="mono">FF-80-12-22</td><td><span class="chip ok">taught in</span></td><td><span class="mono">−66 dBm</span> <span class="chip ok">good</span></td></tr>
                <tr><td>Attic shutter</td><td>FSB61NP</td><td class="mono">05-2C-11-80</td><td>FAM14</td><td class="mono">FF-AA-80-0A</td><td><span class="chip ok">taught in</span></td><td>FAM14 hears it · <span class="muted">no dBm</span></td></tr>
              </tbody>
            </table>
            <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">SENSORS AND PUSH BUTTONS</div>
            <table style="width:100%;border-collapse:collapse">
              <thead><tr><th>Device</th><th>Product</th><th>Address</th><th>Heard by</th><th>Repeated</th><th>Also switches directly</th></tr></thead>
              <tbody>
                <tr><td>Hallway entrance</td><td>FT55</td><td class="mono">FE-D7-1C-4B</td><td>{TAG('FAM14 ✓', 'ok')} {TAG('USB300 −62', 'ok')}</td><td>0 %</td><td>Kitchen ceiling <span class="muted">(bus 1 · pos 3)</span></td></tr>
                <tr><td>Living room climate</td><td>FLGTF</td><td class="mono">05-1A-2B-3C</td><td>{TAG('FAM14 ✓', 'ok')} {TAG('USB300 −71', 'ok')}</td><td>0 %</td><td class="muted">–</td></tr>
                <tr><td>Kitchen window</td><td>FFG7B</td><td class="mono">01-81-B7-44</td><td>{TAG('FAM14 ✓', 'ok')} {TAG('USB300 −74', 'ok')}</td><td>3 %</td><td>Heating kitchen <span class="muted">(bus 1 · pos 10)</span></td></tr>
                <tr><td>Bathroom switch</td><td>FT4F</td><td class="mono">FE-E1-20-07</td><td>{TAG('FAM14 ✓', 'ok')} {TAG('USB300 −80', 'warn')}</td><td>12 %</td><td>Shutter west <span class="muted">(bus 1 · pos 9)</span></td></tr>
                <tr><td>Garden contact</td><td>FTKE</td><td class="mono">FE-DB-0A-1B</td><td>{TAG('FAM14 –', 'bad')} {TAG('USB300 −88', 'bad')}</td><td style="color:#9a4a00;font-weight:500">64 %</td><td class="muted">–</td></tr>
                <tr><td>Weather station</td><td>FWS61</td><td class="mono">FF-D2-66-01</td><td>{TAG('FAM14 ✓', 'ok')} {TAG('USB300 −69', 'ok')}</td><td>0 %</td><td class="muted">–</td></tr>
              </tbody>
            </table>
          </section>

          <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:10px;border-left:4px solid #9aa6b5">
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h2 class="h3">Bus 2 · imported from PCT14</h2><span class="chip bad">gateway not connected</span><span class="muted" style="font-size:12px">FAM14 FF-D0-30-00 - fam14 (Id: 4) · /dev/ttyUSB-imported-4</span>
              <span style="margin-left:auto;display:flex;gap:8px"><button class="btn primary">Connect gateway …</button><a href="WizardGateway.dc.html" class="btn">Scan bus</a></span></div>
            <div style="font-size:13px">66 devices are configured for this bus, but nothing reaches Home Assistant until its FAM14 is plugged in. The modules come from the PCT14 export – positions are not confirmed by a bus scan yet.</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;opacity:.75">
              <span class="card" style="padding:6px 9px;font-size:12px"><span class="mono muted">02</span> <b>FWG14MS</b> weather</span>
              <span class="card" style="padding:6px 9px;font-size:12px"><span class="mono muted">04–13</span> <b>FD2G14</b> 16 DALI groups</span>
              <span class="card" style="padding:6px 9px;font-size:12px"><span class="mono muted">14–23</span> <b>FD2G14</b> 16 DALI groups</span>
              <span class="card" style="padding:6px 9px;font-size:12px"><span class="mono muted">24–27</span> <b>FHK14</b> Flur · WC · Wohnen · Küche 2.OG</span>
              <span class="card" style="padding:6px 9px;font-size:12px"><span class="mono muted">28–37</span> <b>FSB14</b> R1 … R13 · Kippfenster</span>
              <span class="card" style="padding:6px 9px;font-size:12px"><span class="mono muted">38–3D</span> <b>FSR14-2x</b> ×3</span>
            </div>
            <div class="muted" style="font-size:12px">Wireless devices of this import: 3 humidity/temperature sensors (A5-04-02) and 4 push buttons (F6-02-01) – they appear under Wireless as soon as a gateway hears them.</div>
          </section>

          <section class="card" style="padding:14px 18px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;background:#f6f4fb">
            <span class="chip info">simulated</span><b style="font-size:14px">Simulation</b>
            <span class="muted" style="font-size:13px;flex:1">Simulated LAN gateway (mgw-lan) · Simulated USB300 · Simulated FAM14 with 8 bus positions – no hardware, kept apart from the real installation.</span>
            <a href="XSimulation.dc.html" class="btn">Open simulation</a>
          </section>
        </div>

        <aside class="card" style="flex:1 1 300px;max-width:380px;padding:16px 18px;display:flex;flex-direction:column;gap:10px;position:sticky;top:16px">
          <sc-if value="{{{{panelModule}}}}" hint-placeholder-val="{{{{true}}}}">
            <div class="muted" style="font-size:12px">BUS 1 · POSITION <span class="mono">{{{{mPos}}}}</span></div>
            <h2 class="h3" style="font-size:17px">{{{{mProd}}}}</h2>
            <div class="muted" style="font-size:12.5px">{{{{mNote}}}}</div>
            <div class="mono muted" style="font-size:11.5px">{{{{mModel}}}} · {{{{mScan}}}}</div>
            <table style="width:100%;border-collapse:collapse;margin-top:4px">
              <thead><tr><th>Ch</th><th>Name</th><th>HA sender</th><th>PCT14</th><th>Taught-in senders</th></tr></thead>
              <tbody><sc-for list="{{{{mRows}}}}" as="r" hint-placeholder-count="3"><tr><td class="mono">{{{{r.ch}}}}</td><td>{{{{r.name}}}}</td><td><span class="chip" style="{{{{r.st}}}}">{{{{r.ha}}}}</span></td><td class="mono">{{{{r.kf}}}}</td><td class="muted" style="font-size:12px">{{{{r.senders}}}}</td></tr></sc-for></tbody>
            </table>
            <div style="display:flex;gap:8px;flex-wrap:wrap"><a href="WizardBus.dc.html" class="btn">Teach in HA sender</a><button class="btn">Read memory</button></div>
          </sc-if>
          <sc-if value="{{{{panelGateway}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="muted" style="font-size:12px">GATEWAY {{{{gId}}}}</div>
            <h2 class="h3" style="font-size:17px">{{{{gName}}}}</h2>
            <dl style="display:grid;grid-template-columns:auto 1fr;gap:6px 12px;margin:0;font-size:13px">
              <dt class="muted">Type</dt><dd style="margin:0">{{{{gType}}}}</dd>
              <dt class="muted">Port</dt><dd class="mono" style="margin:0">{{{{gPort}}}}</dd>
              <dt class="muted">Base ID</dt><dd class="mono" style="margin:0">{{{{gBase}}}}</dd>
              <dt class="muted">Connected to</dt><dd style="margin:0">{{{{gLink}}}}</dd>
              <dt class="muted">Traffic</dt><dd style="margin:0">{{{{gTraffic}}}}</dd>
              <dt class="muted">Signal</dt><dd style="margin:0">{{{{gSignal}}}}</dd>
            </dl>
            <sc-if value="{{{{gRepeater}}}}" hint-placeholder-val="{{{{true}}}}"><label style="display:flex;gap:8px;align-items:center;font-size:13px">Repeater mode <select style="{SEL}"><option>off</option><option>level 1</option><option>level 2</option></select></label></sc-if>
            <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn">Reconnect</button><button class="btn">Edit</button><button class="btn" style="color:#b42318">Remove …</button></div>
            <div class="muted" style="font-size:12px">{{{{gNote}}}}</div>
          </sc-if>
        </aside>
      </div>
    </sc-if>
    <sc-if value="{{{{isList}}}}" hint-placeholder-val="{{{{false}}}}">
      <section class="card" style="overflow-x:auto">
        <table style="width:100%;border-collapse:collapse">
          <thead><tr><th>Device</th><th>Product</th><th>Address</th><th>Connection</th><th>Reached through</th><th>HA sender</th><th>Room</th></tr></thead>
          <tbody>
            <tr><td>Kitchen ceiling</td><td>FSR14-4x ch 1</td><td class="mono">00-00-00-03</td><td>{TAG('Bus 1 · pos 3', 'info')}</td><td>FAM14 · FGW14-USB</td><td class="mono">00-00-B0-03 ✓</td><td>Kitchen</td></tr>
            <tr><td>Living room dimmer</td><td>FUD14</td><td class="mono">00-00-00-07</td><td>{TAG('Bus 1 · pos 7', 'info')}</td><td>FAM14 · FGW14-USB</td><td class="mono">00-00-B0-07 ✓</td><td>Living room</td></tr>
            <tr><td>Shutter south</td><td>FSB14 ch 1</td><td class="mono">00-00-00-08</td><td>{TAG('Bus 1 · pos 8', 'info')}</td><td>FAM14 · FGW14-USB</td><td class="mono">00-00-B0-08 ✓</td><td>Kitchen</td></tr>
            <tr><td>Heating kitchen</td><td>F4HK14 ch 1</td><td class="mono">00-00-00-0A</td><td>{TAG('Bus 1 · pos 10', 'info')}</td><td>FAM14 · FGW14-USB</td><td><span class="chip warn">missing</span></td><td>Kitchen</td></tr>
            <tr><td>Front door</td><td>FTS14EM in 3</td><td class="mono">00-00-10-03</td><td>{TAG('Bus 1', 'info')}</td><td>FAM14 · FGW14-USB</td><td class="muted">– (sensor)</td><td>Hallway</td></tr>
            <tr><td>Floor lamp</td><td>FSR61NP</td><td class="mono">05-12-9A-10</td><td><span class="chip" style="background:#f0ebfa;color:#5b3fa3">wireless</span></td><td>USB300 −79 dBm</td><td><span class="chip warn">missing</span></td><td>Kitchen</td></tr>
            <tr><td>Hallway entrance</td><td>FT55</td><td class="mono">FE-D7-1C-4B</td><td><span class="chip" style="background:#f0ebfa;color:#5b3fa3">wireless</span></td><td>FAM14 · USB300 −62 dBm</td><td class="muted">– (sensor)</td><td>Hallway</td></tr>
            <tr><td>Garden contact</td><td>FTKE</td><td class="mono">FE-DB-0A-1B</td><td><span class="chip" style="background:#f0ebfa;color:#5b3fa3">wireless</span></td><td>USB300 −88 dBm · 64 % repeated</td><td class="muted">– (sensor)</td><td>Garden</td></tr>
          </tbody>
        </table>
      </section>
    </sc-if>'''

BUS_JS = '''  constructor(p){ super(p); this.state = { tab: 'map', sel: 'm3', gw: null }; }
  renderVals() {
    const M = {
      m1: { pos: 'FAM', prod: 'FAM14 – gateway 0', model: 'is_fam · base ID FF-AA-80-00', scan: 'bus scanned 22:39', note: 'Bus master. Polls the bus, receives radio, writes the memories of the actuators.', rows: [] },
      m3: { pos: '3–6', prod: 'FSR14-4x – 4 channel switch', model: 'model 04-01-72-00 · 4 channels · FSR14_4x', scan: 'memory 128 lines read 22:39', note: 'Addresses 00-00-00-03 … 06 (external FF-AA-80-03 … 06)', rows: [['1', 'Kitchen ceiling', true, '2/51', 'FT55 Hallway entrance (A0)'], ['2', 'Dining', true, '2/51', '–'], ['3', 'Terrace', true, '2/51', 'FT4F Terrace door'], ['4', 'Spare', false, '–', '–']] },
      m7: { pos: '7', prod: 'FUD14 – universal dimmer', model: 'model 04-04-42-00 · 1 channel · FUD14', scan: 'memory read 22:39', note: 'Address 00-00-00-07', rows: [['1', 'Living room dimmer', true, '3/32', 'FT55 Living room (B0/B1)']] },
      m8: { pos: '8–9', prod: 'FSB14 – 2 channel shutter', model: 'model 04-06-57-00 · 2 channels · FSB14', scan: 'memory read 22:39', note: 'Addresses 00-00-00-08 … 09 · travel time not measured', rows: [['1', 'Shutter south', true, '2/31', '–'], ['2', 'Shutter west', true, '2/31', 'FT4F Bathroom switch']] },
      m10: { pos: '10–13', prod: 'F4HK14 – 4 channel heating', model: '4 channels · F4HK14', scan: 'memory read 22:39', note: 'Addresses 00-00-00-0A … 0D · HA sender A5-10-06 not taught in', rows: [['1', 'Heating kitchen', false, '3/65', 'FFG7B Kitchen window'], ['2', 'Heating living', false, '3/65', '–'], ['3', 'Heating bath', false, '3/65', '–'], ['4', 'Heating hall', false, '3/65', '–']] },
      m14: { pos: '14–15', prod: 'FSR14-2x – 2 channel switch', model: '2 channels · FSR14_2x', scan: 'memory read 22:39', note: 'Addresses 00-00-00-0E … 0F', rows: [['1', 'Garden', true, '2/51', '–'], ['2', 'Garage', true, '2/51', '–']] },
      mgw: { pos: '16', prod: 'FGW14-USB – gateway 2', model: 'model 04-FE-1A-00 · FGW14_USB', scan: 'answered the bus scan 22:39', note: 'Found by the bus scan as a bus member and set up as gateway 2. It cannot read or write memories.', rows: [] },
      mts: { pos: '10-01…0A', prod: 'FTS14EM – 10 inputs', model: 'reports with its own addresses', scan: '–', note: 'Nothing to teach in – it only sends.', rows: [['3', 'Front door', null, '–', 'reports D5-00-01'], ['1', 'Bell', null, '–', 'reports RPS']] }
    };
    const G = {
      fam: { id: '0', name: 'FAM14', type: 'Bus gateway with radio receiver (series 14)', port: '/dev/ttyAMA10 · ESP2 · auto reconnect on', base: 'FF-AA-80-00 (+00…+7F, 9 used)', link: 'Bus 1 (master) + radio', traffic: '31 telegrams / min · last 4 s ago', signal: 'not reported by ESP2 gateways', rep: true, note: 'Only a FAM14 can read and write actuator memories.' },
      fgw: { id: '2', name: 'FGW14-USB', type: 'Bus gateway (series 14), no radio', port: '/dev/ttyUSB0 · ESP2 · auto reconnect on', base: 'uses FF-AA-80-00 of gateway 0 (bus link)', link: 'Bus 1', traffic: '29 telegrams / min · last 4 s ago', signal: 'no radio', rep: false, note: 'Shares bus 1 with the FAM14. Useful as a second, independent connection and for the bus burst test.' },
      usb: { id: '1', name: 'USB300', type: 'Radio transceiver (EnOcean USB300)', port: '/dev/ttyUSB1 · ESP3 · auto reconnect on', base: 'FF-80-12-00 (+00…+7F, 2 used)', link: 'Radio only', traffic: '7 telegrams / min · last 12 s ago', signal: '−48 … −88 dBm', rep: false, note: 'Switches the wireless actuators with addresses of its own base ID.' }
    };
    const v = {}, sel = this.state.sel, gw = this.state.gw;
    const onS = 'background:#e6eef8;border:2px solid #1d5aa6', offS = 'background:#fff;border:1px solid #c9d2de';
    Object.keys(M).forEach(k => { v['sel_' + k] = () => this.setState({ sel: k, gw: null }); v['st_' + k] = (!gw && sel === k) ? onS : offS; });
    ['fam', 'fgw', 'usb'].forEach(k => { v['gw_' + k] = () => this.setState({ gw: k }); v['gst_' + k] = gw === k ? onS : offS; });
    const m = M[sel], g = gw ? G[gw] : null;
    const ok = 'background:#e3f3e7;color:#1f6b33', no = 'background:#fff3e0;color:#9a4a00', na = 'background:#eef1f5;color:#384656';
    const map = this.state.tab === 'map', on = 'border:0;background:#1d5aa6;color:#fff', off = 'border:0';
    return Object.assign(v, {
      isMap: map, isList: !map, tabMap: map ? on : off, tabList: map ? off : on,
      toMap: () => this.setState({ tab: 'map' }), toList: () => this.setState({ tab: 'list' }),
      panelModule: !g, panelGateway: !!g,
      mPos: m.pos, mProd: m.prod, mNote: m.note,
      mModel: m.model, mScan: m.scan, mRows: m.rows.map(r => ({ ch: r[0], name: r[1], ha: r[2] === null ? 'sensor' : (r[2] ? 'taught in' : 'missing'), st: r[2] === null ? na : (r[2] ? ok : no), kf: r[3], senders: r[4] })),
      gId: g ? g.id : '', gName: g ? g.name : '', gType: g ? g.type : '', gPort: g ? g.port : '', gBase: g ? g.base : '', gLink: g ? g.link : '',
      gTraffic: g ? g.traffic : '', gSignal: g ? g.signal : '', gRepeater: !!(g && g.rep), gNote: g ? g.note : ''
    });
  }'''

page('XGateways.dc.html', 'gateways', 'Buses & radio', 'Which devices share a bus, which are wireless – and through which gateways Home Assistant reaches them',
     '<a href="WizardBusGateway.dc.html" class="btn">+ Add gateway</a><a href="WizardStart.dc.html" class="btn primary">+ Add</a>',
     BUS_BODY, BUS_JS, h=1500)

# hint on the gateway of the outside world: the USB300 is in the svg, its card in the wireless section header
BUS_BODY_NOTE = None

# ======================================================================= live telegrams
T = []
GWN = {'FAM14': 'EnOcean Gateway - fam14 (Id: 0)', 'FAM14 1.OG': 'FAM14 FF-D0-20-80 - fam14 (Id: 1)', 'USB300': 'USB300 - enocean-usb300 (Id: 2)', 'Simulator': 'Simulated FAM14 - fam14 (Id: 3)'}
MTN = {'RPS': 'RPSMessage', '4BS': 'Regular4BSMessage', '1BS': 'Regular1BSMessage'}
def trow(time, d, gw, addr, local, dev, eep, mt, st, data, sig, vals, cls='', unknown=False, sim=False):
    gw = GWN.get(gw, gw); mt = MTN.get(mt, mt); st = '0x' + st; data = data.replace(' ', '-')
    dirc = '<span style="color:#1d5aa6">↑ out</span>' if d == 'out' else '<span style="color:#2e8540">↓ in</span>'
    devcell = (f'{UNK} <button class="btn" onClick="{{{{openIdentify}}}}" style="min-height:26px;padding:2px 8px;font-size:12px">identify…</button>' if unknown else dev)
    T.append(f'<tr style="{cls}"><td class="mono">{time}</td><td>{dirc}</td><td>{gw}{(" " + TAG("simulated", "info")) if sim else ""}</td>'
             f'<td class="mono">{addr}{HINT("bus " + local) if local else ""}</td><td>{devcell}</td><td class="mono">{eep}</td><td>{mt}</td>'
             f'<td class="mono">{st}</td><td class="mono">{data}</td><td class="mono">{sig}</td><td style="font-size:12.5px">{vals}</td></tr>')

trow('22:41:07.412', 'in', 'FAM14', 'FE-F1-4A-2B', '', 'Button FE-F1-4A-2B' + HINT('binary_sensor.eltako_fe_c6_08_d1'), 'F6-02-01', 'RPS', '30', '30', '–', '<b>button</b> A0 · <b>pressed</b> yes')
trow('22:41:07.418', 'in', 'FAM14 1.OG', 'FE-F1-4A-2B', '', 'Button FE-F1-4A-2B' + HINT('binary_sensor.eltako_fe_c6_08_d1'), 'F6-02-01', 'RPS', '30', '30', '–', '<b>button</b> A0 · <b>pressed</b> yes')
trow('22:41:07.421', 'in', 'USB300', 'FE-F1-4A-2B', '', 'Button FE-F1-4A-2B' + HINT('binary_sensor.eltako_fe_c6_08_d1'), 'F6-02-01', 'RPS', '30', '30', '−63 dBm', '<b>button</b> A0 · <b>pressed</b> yes')
trow('22:41:05.010', 'out', 'USB300', 'FF-80-12-01', '', '→ Terrasse ' + TAG('sender', 'grey'), 'A5-38-08', '4BS', '00', '01 00 00 09', '–', '<b>command</b> 1 switch · <b>on</b> yes', 'background:#f4f8fd')
trow('22:41:05.081', 'in', 'USB300', '05-12-9A-10', '', 'Terrasse ' + TAG('actuator') + HINT('light.eltako_05_12_9a_10'), 'M5-38-08', 'RPS', '30', '70', '−64 dBm', '<b>state</b> on')
trow('22:41:07.602', 'in', 'FAM14', 'FF-D0-10-2A', '00-00-00-2A', 'FSB14 - R1 ' + TAG('actuator') + HINT('cover.eltako_gw_0_00_00_00_2a'), 'G5-3F-7F', 'RPS', '30', '01', '–', '<b>state</b> opening')
trow('22:41:02.100', 'out', 'FAM14', '00-00-B0-32', '', '→ FSR14-2x - Aussenbel. West ' + TAG('sender', 'grey'), 'A5-38-08', '4BS', '00', '01 00 00 09', '–', '<b>command</b> 1 switch · <b>on</b> yes', 'background:#f4f8fd')
trow('22:41:02.164', 'in', 'FAM14', 'FF-D0-10-32', '00-00-00-32', 'FSR14-2x - Aussenbel. West ' + TAG('actuator') + HINT('light.eltako_gw_0_00_00_00_32'), 'M5-38-08', 'RPS', '30', '70', '–', '<b>state</b> on')
trow('22:40:55.031', 'in', 'FAM14 1.OG', '05-3A-20-10', '', 'Humidity Temperature Sensor 05-3A-20-10' + HINT('sensor.eltako_81_0d_8a_d3_temperature, …_humidity'), 'A5-04-02', '4BS', '00', '00 82 7F 0A', '–', '<b>humidity</b> 52.0 % · <b>temperature</b> 20.6 °C')
trow('22:40:41.907', 'in', 'FAM14 1.OG', '00-00-18-01', '', '', 'F6-02-01' + HINT('probably'), 'RPS', '30', '70', '–', '<b>button</b> B0 · <b>pressed</b> yes', 'background:#fff8ec', unknown=True)
trow('22:40:30.218', 'in', 'FAM14', '05-3A-1D-AD', '', 'Humidity Temperature Sensor 05-3A-1D-AD' + HINT('sensor.eltako_81_0d_8a_8b_temperature, …_humidity'), 'A5-04-02', '4BS', '00', '00 6E 87 0A', '–', '<b>humidity</b> 44.0 % · <b>temperature</b> 23.2 °C')
trow('22:40:21.554', 'in', 'FAM14', 'FF-D0-10-02', '00-00-00-02', 'FWG14MS - 00-00-00-02' + HINT('sensor.eltako_gw_0_00_00_00_02_*'), 'A5-13-01', '4BS', '00', '1E 5A 03 18', '–', '<b>dawn</b> 118 lx · <b>temperature</b> 2.4 °C · <b>wind</b> 0.8 m/s')
trow('22:40:12.004', 'in', 'Simulator', 'FF-C0-03-01', '00-00-00-01', 'Light' + HINT('simulated FAM14'), 'M5-38-08', 'RPS', '30', '50', '–', '<b>state</b> off', 'background:#f6f4fb', sim=True)

FRAME_ON = esp2(0x6B, 7, [1, 0, 0, 9], [0, 0, 0xB0, 3], 0)
JSON_REC = '''{
  "seq": 12345, "timestamp": "2026-12-03T21:41:07.412+00:00", "timestamp_ms": 1796334067412,
  "direction": "incoming", "gateway_id": 0, "gateway_name": "EnOcean Gateway - fam14 (Id: 0)",
  "gateway_type": "fam14", "simulated": false, "protocol": "ESP2", "msg_type": "RPSMessage", "org": "0x05",
  "address": "FE-F1-4A-2B", "known": true, "role": "device", "eep": "F6-02-01",
  "device_name": "Button FE-F1-4A-2B", "entity_ids": ["binary_sensor.eltako_fe_c6_08_d1"],
  "area": "Erdgeschoss", "status": "0x30", "data": "30", "rp_count": 0, "t21": true, "nu": true,
  "repeated": false, "rssi_dbm": null,
  "raw": "''' + esp2(0x0B, 5, [0x30, 0, 0, 0], [0xFE, 0xC6, 0x08, 0xD1], 0x30) + '''",
  "decoded_eep": "F6-02-01", "decoded_source": "configured", "decoded": {"button": "A0", "pressed": true}
}'''

TELE_BODY = f'''    <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
      <span style="{PILL};{{{{livePill}}}}">{{{{liveLabel}}}}</span><span style="{PILL}">12 345 total</span><span style="{PILL}">38 / min</span>
      <span style="{PILL}" title="/config/eltako_telegrams.log – rotates after 7 days">8 412 written</span>
      <span style="{PILL};background:#e3f3e7;border-color:#9fd3ad" title="http://influxdb:8086 – bucket eltako">54 210 exported</span>
      <a href="XStatistics.dc.html" style="{PILL};text-decoration:none" title="Analyse the recorded history in Grafana">Grafana ↗</a>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <input type="search" aria-label="Filter" placeholder="Filter address, device, EEP, entity, data, value…" style="{INP};width:280px">
      <select style="{SEL}"><option>all gateways</option><option>EnOcean Gateway - fam14 (Id: 0)</option><option>FAM14 FF-D0-20-80 - fam14 (Id: 1)</option><option>USB300 - enocean-usb300 (Id: 2)</option><option>FAM14 FF-D0-30-00 - fam14 (Id: 4)</option><option>Simulated FAM14 - fam14 (Id: 3)</option></select>
      <select style="{SEL}"><option>all directions</option><option>incoming</option><option>outgoing</option></select>
      <label style="font-size:13px;display:flex;gap:5px;align-items:center"><input type="checkbox"> only unknown</label>
      <button class="btn" onClick="{{{{togglePause}}}}">{{{{pauseLabel}}}}</button>
      <span style="flex:1"></span>
      <button class="btn primary" onClick="{{{{toggleSend}}}}">{{{{sendLabel}}}}</button>
      <button class="btn" onClick="{{{{syncGrafana}}}}" title="Push the dashboards shipped with the integration into the configured Grafana">Sync dashboards</button>
      <button class="btn">Export CSV</button><button class="btn">Export JSONL</button><button class="btn">Import telegrams</button>
      <button class="btn" style="color:#b42318">Clear</button>
    </div>
    <sc-if value="{{{{synced}}}}" hint-placeholder-val="{{{{false}}}}">
      <section class="card" style="padding:12px 16px;border-color:#9fd3ad;background:#f4fbf6;font-size:13px;display:flex;gap:12px;align-items:flex-start">
        <div style="flex:1"><b>5 dashboard(s) synced to http://grafana:3000 (folder 'Eltako')</b>
          <div class="mono" style="margin-top:4px;line-height:1.6">✓ Eltako - Telegram overview<br>✓ Eltako - Telegrams per device<br>✓ Eltako - Device analysis<br>✓ Eltako - Errors and bus health<br>✓ Eltako - Product and test inspector</div></div>
        <button class="btn" onClick="{{{{syncGrafana}}}}">OK</button>
      </section>
    </sc-if>
    <sc-if value="{{{{send}}}}" hint-placeholder-val="{{{{false}}}}">
      <section class="card" style="padding:14px 16px;display:flex;flex-direction:column;gap:12px;border-color:#9fb4cf">
        <h2 class="h3">Send telegram</h2>
        <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">
          <label class="muted" style="display:flex;flex-direction:column;gap:4px;font-size:12px">Gateway<select style="{SEL}"><option>0: FAM14</option><option>1: USB300</option><option>2: FGW14-USB</option></select></label>
          <label class="muted" style="display:flex;flex-direction:column;gap:4px;font-size:12px">What to send<select style="{SEL}"><option>EEP fields</option><option>profile teach-in (sensor announces itself)</option><option>ELTAKO teach-in (actuator learns the sender)</option><option>raw ESP2 hex</option></select></label>
          <label class="muted" style="display:flex;flex-direction:column;gap:4px;font-size:12px">EEP<select style="{SEL}"><option>A5-38-08</option><option>H5-3F-7F</option><option>F6-02-01</option><option>A5-10-06</option></select></label>
          <label class="muted" style="display:flex;flex-direction:column;gap:4px;font-size:12px">Sender ID<input class="mono" value="00-00-B0-03" style="{INP}"></label>
          <label class="muted" style="display:flex;flex-direction:column;gap:4px;font-size:12px">command<select style="{SEL}"><option>1 – switching</option><option>2 – dimming</option></select></label>
          <label class="muted" style="display:flex;flex-direction:column;gap:4px;font-size:12px">switching command<select style="{SEL}"><option>on</option><option>off</option></select></label>
          <label class="muted" style="display:flex;flex-direction:column;gap:4px;font-size:12px">time (0.1 s)<input value="0" style="{INP}"></label>
          <div style="display:flex;align-items:flex-end"><button class="btn primary">Send</button></div>
        </div>
        <div class="mono" style="background:#0f1a2a;color:#d6e4f5;border-radius:8px;padding:8px 10px">{FRAME_ON} <span style="color:#9fb4cf">· TRT 4BS · DB3 01 command switching · DB0 09 data + on · sender 00-00-B0-03</span></div>
      </section>
    </sc-if>
    <section class="card" style="overflow-x:auto">
      <table style="width:100%;border-collapse:collapse">
        <thead><tr><th>Time</th><th>Dir</th><th>Gateway</th><th>Address</th><th>Device / Entity</th><th>EEP</th><th>Message type</th><th>Status</th><th>Data</th><th>Signal</th><th>Values</th></tr></thead>
        <tbody>
          <tr onClick="{{{{toggleDetail}}}}" style="cursor:pointer">{T[0][T[0].index('>')+1:-5]}</tr>
          <sc-if value="{{{{detail}}}}" hint-placeholder-val="{{{{false}}}}"><tr><td colspan="11" style="background:#f6f8fb"><pre class="mono" style="margin:0;white-space:pre-wrap;font-size:11.5px">{JSON_REC}</pre></td></tr></sc-if>
          {''.join(T[1:])}
        </tbody>
      </table>
    </section>
    <p class="muted" style="font-size:12px;margin:0">Showing 13 of 500 buffered telegrams (newest first). Click a row to see the complete record. The buffer size can be changed with <code>telegram_log_buffer_size</code>. A radio telegram appears once per gateway that heard it (FAM14 EG, FAM14 1.OG and the USB300 hear the same push buttons – only the USB300 reports dBm).</p>
    <sc-if value="{{{{identify}}}}" hint-placeholder-val="{{{{false}}}}">
      <div style="position:fixed;inset:0;background:rgba(20,30,45,.55);display:flex;align-items:center;justify-content:center;z-index:20;padding:20px">
        <div role="dialog" aria-label="What is this address" style="width:640px;max-width:100%;background:#fff;border-radius:16px;box-shadow:0 20px 60px rgba(0,0,0,.3);padding:22px 24px;display:flex;flex-direction:column;gap:12px">
          <div style="display:flex;gap:10px;align-items:center"><h2 style="margin:0;font-size:19px;font-weight:500;flex:1">00-00-18-01 {UNK}</h2><button class="btn" onClick="{{{{closeIdentify}}}}">×</button></div>
          <dl style="display:grid;grid-template-columns:auto 1fr;gap:5px 14px;margin:0;font-size:13px">
            <dt class="muted">Seen</dt><dd style="margin:0">4 telegrams · first 21:58:03 · last 22:40:41</dd>
            <dt class="muted">Message types</dt><dd style="margin:0">RPSMessage (4) · data 70 / 50 / 00</dd>
            <dt class="muted">Received by</dt><dd style="margin:0">FAM14 FF-D0-20-80 (Id: 1) · no dBm (ESP2)</dd>
            <dt class="muted">Known from</dt><dd style="margin:0">taught into FSB14 R9 (bus 1.OG, address 55) as DIRECTION_PUSH_BUTTON_TOP_ON – the PCT14 import skipped it: local address class 00-00-18-xx is unknown</dd>
          </dl>
          <table style="width:100%;border-collapse:collapse"><thead><tr><th>Possible profile</th><th>Confidence</th><th>Why</th><th>Devices</th><th></th></tr></thead><tbody>
            <tr><td class="mono">F6-02-01</td><td><span class="chip ok">high</span></td><td>RPS with press/release pairs + PCT14 key function</td><td>FT55, FT4F, F4T55E</td><td><a href="WizardSender.dc.html" class="btn" style="min-height:28px;padding:3px 10px">add</a></td></tr>
            <tr><td class="mono">F6-10-00</td><td><span class="chip grey">low</span></td><td>RPS, but no handle values</td><td>FFG7B</td><td><a href="WizardSender.dc.html" class="btn" style="min-height:28px;padding:3px 10px">add</a></td></tr>
          </tbody></table>
          <div style="display:flex;gap:10px;justify-content:flex-end"><a href="SensorPicker.dc.html" class="btn">All sensors &amp; EEPs</a><a href="WizardSender.dc.html" class="btn primary">+ Add device</a></div>
        </div>
      </div>
    </sc-if>'''

TELE_JS = '''  constructor(p){ super(p); this.state = { paused: false, send: false, detail: false, identify: false, synced: false }; }
  renderVals() {
    const s = this.state;
    return { pauseLabel: s.paused ? 'Resume' : 'Pause', liveLabel: s.paused ? 'paused' : 'live', livePill: s.paused ? 'background:#fff3e0;border-color:#f0b35a' : 'background:#e3f3e7;border-color:#9fd3ad',
      togglePause: () => this.setState({ paused: !s.paused }), send: s.send, sendLabel: s.send ? 'Close send form' : 'Send telegram', toggleSend: () => this.setState({ send: !s.send }),
      detail: s.detail, toggleDetail: () => this.setState({ detail: !s.detail }), identify: s.identify, openIdentify: () => this.setState({ identify: true }), closeIdentify: () => this.setState({ identify: false }),
      synced: s.synced, syncGrafana: () => this.setState({ synced: !s.synced }) };
  }'''

page('XTelegrams.dc.html', 'telegrams', 'Live telegrams', 'All EnOcean telegrams received and sent by the configured gateways',
     '', TELE_BODY, TELE_JS, h=1100)

# ======================================================================= radio reception (gateway comparison)
RADIO_BODY = f'''    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <input type="search" aria-label="Filter" placeholder="Filter address, device, gateway, data…" style="{INP};width:250px">
      <label class="muted" style="font-size:13px;display:flex;gap:6px;align-items:center" title="How far apart two receptions may be to count as the same transmission">window <select style="{SEL}"><option>50 ms</option><option>100 ms</option><option selected>200 ms</option><option>300 ms</option><option>500 ms</option><option>1000 ms</option><option>2000 ms</option></select></label>
      <label class="muted" style="font-size:13px;display:flex;gap:6px;align-items:center">sender <select style="{SEL}"><option>all senders</option><option>FE-D7-1C-4B Hallway entrance</option><option>FE-DB-0A-1B</option></select></label>
      <span style="flex:1"></span>
      <button class="btn">Analyse now</button><button class="btn">Export CSV</button><button class="btn" style="color:#b42318">Reset</button>
    </div>
    {CARDS(KPI('1 328', 'Telegrams compared', '', '2 611 receptions in the buffer'), KPI('1 070', 'Seen by several gateways', '', '258 by one only'), KPI('3', 'Received differently', 'warn', 'message type, data or status'), KPI('0', 'Read differently', 'good', 'another profile or other values'), KPI('41', 'Only a repeater hop apart', '', 'normal in a network with repeaters'), KPI('182', 'Somebody missed it', 'warn', 'at least one gateway'))}
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-size:13px">
      <span class="muted">Compare gateways</span>
      <button class="btn primary" style="min-height:28px;padding:3px 10px">all</button><button class="btn" style="min-height:28px;padding:3px 10px">FAM14</button><button class="btn" style="min-height:28px;padding:3px 10px">USB300</button>
      <span class="muted" style="font-size:12px;margin-left:8px">FGW14-USB is not listed: it has no radio, its bus telegrams are left out on purpose.</span>
    </div>
    <div style="display:flex;gap:10px;align-items:center;font-size:12px;flex-wrap:wrap" class="muted">
      <span class="chip bad">problem</span> not received or not read the same way, or a gateway which hears nothing
      <span class="chip warn">worth a look</span> somebody missed it, only over a repeater, weak signal
      <span class="chip grey">normal</span>
    </div>
    {H('Per gateway')}
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>Gateway</th><th>Received</th><th>Rate</th><th>Missed</th><th>First</th><th>Alone</th><th>Path</th><th>Disagreed</th><th>Signal (avg)</th></tr></thead>
      <tbody>
        <tr><td>EnOcean Gateway - fam14 (Id: 0)</td><td>1 204</td><td>91 %</td><td style="background:#fff8ec">124</td><td>612</td><td>134</td><td>direct 92 % · 1 hop 8 %</td><td>0{HINT('3 without majority')}</td><td class="muted">–</td></tr>
        <tr><td>USB300 - enocean-usb300 (Id: 1)</td><td>1 194</td><td>90 %</td><td style="background:#fff8ec">58</td><td>458</td><td>124</td><td>direct 97 % · 1 hop 3 %</td><td>0{HINT('3 without majority')}</td><td class="mono">−69 dBm</td></tr>
      </tbody></table></section>
    <p class="muted" style="font-size:12px;margin:0">"Missed" only counts telegrams which happened after the gateway had shown up for the first time, and a telegram the gateway sent itself is never counted as missed.</p>
    {H('Gateway against gateway')}
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>Pair</th><th>Both</th><th>Only A</th><th>Only B</th><th>Neither</th><th>Received differently</th><th>Read differently</th><th>Different path</th><th>Signal Δ</th></tr></thead>
      <tbody><tr style="background:#fde8e6"><td>EnOcean Gateway - fam14 (Id: 0) {HINT('vs. USB300 - enocean-usb300 (Id: 1)')}</td><td>1 070{HINT('of 1 328')}</td><td style="background:#fff8ec">134</td><td style="background:#fff8ec">124</td><td>0</td><td>3{HINT('1 067 identical')}</td><td>0</td><td style="background:#fff8ec">41</td><td>–</td></tr></tbody></table></section>
    {H('Where the differences are')}
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>What differs</th><th>Telegrams</th><th>On which device</th><th>Which gateway differs</th></tr></thead>
      <tbody><tr><td>{TAG('status', 'warn')} status byte</td><td>3</td><td>Garden contact <span class="mono muted">FE-DB-0A-1B</span></td><td class="muted">no majority with two gateways</td></tr>
             <tr><td>{TAG('repeater', 'grey')} repeater count</td><td>41</td><td>Garden contact (38) · Bathroom switch (3)</td><td class="muted">no majority with two gateways</td></tr></tbody></table></section>
    {H('Which gateway receives which device')}
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>Address</th><th>Device</th><th>Telegrams</th><th>Differing</th><th>FAM14</th><th>USB300</th><th>Last seen</th></tr></thead>
      <tbody>
        <tr><td class="mono">FE-D7-1C-4B</td><td>Hallway entrance</td><td>96</td><td>0</td><td>96</td><td>96 <span class="mono muted">−62</span></td><td class="mono">22:41:07</td></tr>
        <tr><td class="mono">05-1A-2B-3C</td><td>Living room climate</td><td>288</td><td>0</td><td>281</td><td>288 <span class="mono muted">−71</span></td><td class="mono">22:40:55</td></tr>
        <tr><td class="mono">05-12-9A-10</td><td>Floor lamp</td><td>12</td><td>0</td><td>12</td><td style="background:#fff8ec">9 <span class="mono muted">−79</span></td><td class="mono">22:31:02</td></tr>
        <tr style="background:#fde8e6"><td class="mono">FE-DB-0A-1B</td><td>{UNK}</td><td>31</td><td>3</td><td style="background:#fff8ec">0</td><td>31 <span class="mono muted">−88</span></td><td class="mono">22:40:41</td></tr>
      </tbody></table></section>
    {H('One telegram, every gateway')}
    <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;font-size:13px"><span class="muted">Show</span>
      <button class="btn primary" style="min-height:28px;padding:3px 10px">all <b>1 328</b></button><button class="btn" style="min-height:28px;padding:3px 10px">identical <b>1 067</b></button><button class="btn" style="min-height:28px;padding:3px 10px">received differently <b>3</b></button><button class="btn" style="min-height:28px;padding:3px 10px">read differently <b>0</b></button><button class="btn" style="min-height:28px;padding:3px 10px">repeater hop only <b>41</b></button><button class="btn" style="min-height:28px;padding:3px 10px">somebody missed it <b>182</b></button><button class="btn" style="min-height:28px;padding:3px 10px">only one gateway <b>258</b></button><button class="btn" style="min-height:28px;padding:3px 10px">repeated <b>44</b></button>
      <span class="muted" style="font-size:12px">Filters this table only.</span></div>
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>Time</th><th>Address</th><th>Device</th><th>Gateways</th><th>Signal per gateway</th><th>Difference</th><th>Spread</th><th>Signal Δ</th></tr></thead>
      <tbody>
        <tr onClick="{{{{toggleBurst}}}}" style="cursor:pointer;background:#fde8e6"><td class="mono">22:40:41.907</td><td class="mono">FE-DB-0A-1B</td><td>{UNK}</td><td>1</td><td><i class="muted">USB300</i> <span class="mono">−88</span> <span class="chip warn">missing: FAM14</span></td><td><span class="chip warn">status</span></td><td>0 ms</td><td>–</td></tr>
        <sc-if value="{{{{burst}}}}" hint-placeholder-val="{{{{false}}}}"><tr><td colspan="8" style="background:#f6f8fb">
          <table style="width:100%;border-collapse:collapse"><thead><tr><th>Gateway</th><th>Offset</th><th>Message type</th><th>ORG</th><th>Data</th><th>Status</th><th>Path</th><th>Signal</th><th>Read as</th><th>Values</th></tr></thead>
          <tbody><tr><td>USB300</td><td>0 ms</td><td>RPS</td><td class="mono">F6</td><td class="mono">10</td><td class="mono">31</td><td>1 hop</td><td class="mono">−88 dBm</td><td class="mono">F6-02-01 ?</td><td>button A1 pressed</td></tr>
                 <tr><td>FAM14</td><td colspan="9" class="muted">not received</td></tr></tbody></table></td></tr></sc-if>
        <tr><td class="mono">22:41:07.412</td><td class="mono">FE-D7-1C-4B</td><td>Hallway entrance</td><td>2</td><td><i class="muted">FAM14</i> ok &nbsp; <i class="muted">USB300</i> <span class="mono">−62</span></td><td class="muted">identical</td><td>6 ms</td><td>–</td></tr>
        <tr><td class="mono">22:40:55.031</td><td class="mono">05-1A-2B-3C</td><td>Living room climate</td><td>2</td><td><i class="muted">FAM14</i> ok &nbsp; <i class="muted">USB300</i> <span class="mono">−71</span></td><td class="muted">identical</td><td>4 ms</td><td>–</td></tr>
        <tr style="background:#fff8ec"><td class="mono">22:31:02.540</td><td class="mono">05-12-9A-10</td><td>Floor lamp</td><td>1</td><td><i class="muted">FAM14</i> ok <span class="chip warn">missing: USB300</span></td><td class="muted">identical</td><td>0 ms</td><td>–</td></tr>
      </tbody></table></section>
    <p class="muted" style="font-size:12px;margin:0">Only radio telegrams are compared: bus traffic (polling, discovery, memory) and the telegrams of actuators on an RS485 bus reach their gateway over the wire. Signal strength comes from ESP3 transceivers only.</p>'''

RADIO_JS = '''  constructor(p){ super(p); this.state = { burst: false }; }
  renderVals() { return { burst: this.state.burst, toggleBurst: () => this.setState({ burst: !this.state.burst }) }; }'''

page('XCoverage.dc.html', 'coverage', 'Radio reception', 'The same radio telegram as every gateway received it: who hears what, where they differ and how strong the signal is',
     '', RADIO_BODY, RADIO_JS, h=1750)

# ======================================================================= reception (site survey)
BAR = lambda dbm, warn=False: f'<div style="height:6px;border-radius:999px;background:#e6eaf0;overflow:hidden;min-width:70px"><i style="display:block;height:100%;width:{max(0,min(100,(dbm+100)/60*100)):.0f}%;background:{"#e09a2b" if warn else "#1d5aa6"};border-radius:999px"></i></div>'
QT = lambda q, warn=False: f'<span style="font-size:11px;padding:1px 7px;border-radius:10px;background:{"#e09a2b;color:#212121" if warn else "#e6eaf0"}">{q}</span>'
REC_BODY = f'''    <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
      <span style="{PILL};background:#e3f3e7;border-color:#9fd3ad">412 telegrams</span><span style="{PILL}">{{{{spotCount}}}} spots</span>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <select style="{SEL}" title="A short window follows you while you walk, a long one judges a position"><option>last minute</option><option>last 5 minutes</option><option>last 15 minutes</option><option selected>last hour</option></select>
      <select style="{SEL}" title="Watch one transmitter only – the one you carry around"><option>every transmitter</option><option>FE-D7-1C-4B · Hallway entrance</option><option>FE-DB-0A-1B</option></select>
      <span style="flex:1"></span>
      <input type="search" placeholder="Name of this spot…" value="Garden shed" style="{INP};width:180px">
      <button class="btn primary" onClick="{{{{saveSpot}}}}">◉ Save this spot</button><button class="btn">Export CSV</button><button class="btn" style="color:#b42318" onClick="{{{{clearSpots}}}}">Clear spots</button>
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px">
      <div class="card" style="padding:12px 14px;border-left:4px solid #9aa6b5;display:flex;flex-direction:column;gap:6px">
        <div style="font-weight:500">((‧)) FAM14</div><div style="font-size:24px;font-weight:600">–</div>{BAR(-100)}
        <div class="muted" style="font-size:12px">no signal strength reported</div>
        <div class="muted" style="font-size:12px">204 telegrams of 9 transmitters · 3.4/min</div>
        <div class="muted" style="font-size:12px">8% repeated</div>
      </div>
      <div class="card" style="padding:12px 14px;border-left:4px solid #2e8540;display:flex;flex-direction:column;gap:6px">
        <div style="font-weight:500">((‧)) USB300</div><div style="font-size:24px;font-weight:600">−69 <small class="muted" style="font-size:12px;font-weight:400">dBm average</small></div>{BAR(-69)}
        <div class="muted" style="font-size:12px">{QT('good')} survives a closed door</div>
        <div class="muted" style="font-size:12px">208 telegrams of 11 transmitters · 3.5/min</div>
        <div class="muted" style="font-size:12px">3% repeated</div>
      </div>
    </div>
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>Transmitter</th><th>Gateway</th><th>Signal</th><th>last</th><th>avg</th><th>min / max</th><th>Telegrams</th><th>Repeated</th><th>Last heard</th></tr></thead>
      <tbody>
        <tr><td class="mono">FE-D7-1C-4B{HINT('Hallway entrance')}</td><td>USB300</td><td>{BAR(-62)} {QT('good')}</td><td class="mono">−61</td><td class="mono">−62</td><td class="mono">−66 / −58</td><td>48{HINT('0.8/min')}</td><td>0%</td><td class="mono">03.12. 22:41:07</td></tr>
        <tr><td class="mono">FE-D7-1C-4B{HINT('Hallway entrance')}</td><td>FAM14</td><td><span class="muted" style="font-size:12px">no dBm</span></td><td class="mono">-</td><td class="mono">-</td><td class="mono">-</td><td>48{HINT('0.8/min')}</td><td>0%</td><td class="mono">03.12. 22:41:07</td></tr>
        <tr><td class="mono">05-1A-2B-3C{HINT('Living room climate')}</td><td>USB300</td><td>{BAR(-71)} {QT('fair')}</td><td class="mono">−70</td><td class="mono">−71</td><td class="mono">−75 / −68</td><td>24{HINT('0.4/min')}</td><td>0%</td><td class="mono">03.12. 22:40:55</td></tr>
        <tr style="background:#fff8ec"><td class="mono">05-12-9A-10{HINT('Floor lamp')}</td><td>USB300</td><td>{BAR(-79, True)} {QT('weak', True)}</td><td class="mono">−81</td><td class="mono">−79</td><td class="mono">−84 / −76</td><td>9{HINT('0.2/min')}</td><td>11%{HINT('1 of 9')}</td><td class="mono">03.12. 22:31:02</td></tr>
        <tr style="background:#fff8ec"><td class="mono">FE-DB-0A-1B</td><td>USB300</td><td>{BAR(-88, True)} {QT('weak', True)}</td><td class="mono">−88</td><td class="mono">−88</td><td class="mono">−91 / −85</td><td>31{HINT('0.5/min')}</td><td style="color:#9a4a00;font-weight:500">64%{HINT('20 of 31')}</td><td class="mono">03.12. 22:40:41</td></tr>
      </tbody></table></section>
    {H('Measured spots', '{{spotCount}} saved in this browser')}
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>Spot</th><th>Measured</th><th>Gateway</th><th>Signal</th><th>Quality</th><th>Telegrams</th><th>Repeated</th><th></th></tr></thead>
      <tbody>
        <tr><td rowspan="2"><b>Utility room (planned)</b></td><td rowspan="2" class="mono">03.12. 21:14</td><td>USB300</td><td class="mono">−58 dBm</td><td>{QT('excellent')}</td><td>40</td><td>0%</td><td rowspan="2"><button class="btn" style="min-height:26px;padding:2px 8px;font-size:12px;color:#b42318">remove</button></td></tr>
        <tr><td>FAM14</td><td class="mono">-</td><td>-</td><td>40</td><td>0%</td></tr>
        <tr><td><b>Attic</b></td><td class="mono">03.12. 21:26</td><td>USB300</td><td class="mono">−84 dBm</td><td>{QT('weak', True)}</td><td>22</td><td style="color:#9a4a00;font-weight:500">27%</td><td><button class="btn" style="min-height:26px;padding:2px 8px;font-size:12px;color:#b42318">remove</button></td></tr>
        <sc-if value="{{{{newSpot}}}}" hint-placeholder-val="{{{{false}}}}"><tr style="background:#f4fbf6"><td><b>Garden shed</b></td><td class="mono">03.12. 22:42</td><td>USB300</td><td class="mono">−86 dBm</td><td>{QT('weak', True)}</td><td>31</td><td style="color:#9a4a00;font-weight:500">64%</td><td><button class="btn" style="min-height:26px;padding:2px 8px;font-size:12px;color:#b42318">remove</button></td></tr></sc-if>
      </tbody></table></section>
    <p class="muted" style="font-size:12px;margin:0;line-height:1.5">Only <b>radio</b> telegrams are surveyed: what a gateway read off its RS485 wire says nothing about radio coverage and is left out. The signal strength is what an <b>ESP3</b> transceiver reports (FAM-USB, USB300, LAN gateways); a FAM14 receives by radio but reports none – for it the counters and the repeater share are the measurement. <b>Repeated</b> means the telegram arrived through a repeater instead of directly.</p>'''

REC_JS = '''  constructor(p){ super(p); this.state = { saved: false, cleared: false }; }
  renderVals() { const n = this.state.cleared ? 0 : (this.state.saved ? 3 : 2);
    return { newSpot: this.state.saved && !this.state.cleared, spotCount: String(n), saveSpot: () => this.setState({ saved: true, cleared: false }), clearSpots: () => this.setState({ cleared: true, saved: false }) }; }'''

page('XReception.dc.html', 'reception', 'Reception', 'How well the gateways hear – signal strength, repeaters and coverage',
     '', REC_BODY, REC_JS, h=1150)

# ======================================================================= statistics + grafana
GRAFANA = f'''    {H('Grafana', 'InfluxDB bucket eltako · http://grafana:3000')}
    <section class="card" style="padding:14px 16px;display:flex;flex-direction:column;gap:12px">
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><span class="chip ok">54 210 exported</span><span class="muted" style="font-size:13px;flex:1">Every telegram goes to InfluxDB with gateway, direction, address, EEP, area and the decoded values. The dashboards below are shipped with the integration.</span><button class="btn">Sync dashboards</button></div>
      <table style="width:100%;border-collapse:collapse">
        <thead><tr><th>Dashboard</th><th>Panels</th><th>Variables</th><th>Answers</th><th></th></tr></thead>
        <tbody>
          <tr><td><b>Eltako - Telegram overview</b></td><td>12</td><td class="mono">bucket, measurement</td><td>rate per gateway and direction, top addresses, unknown devices</td><td><a href="#" class="btn" style="min-height:28px;padding:3px 10px">Open ↗</a></td></tr>
          <tr><td><b>Eltako - Telegrams per device</b></td><td>5</td><td class="mono">device</td><td>count, interval, first/last telegram per device</td><td><a href="#" class="btn" style="min-height:28px;padding:3px 10px">Open ↗</a></td></tr>
          <tr><td><b>Eltako - Device analysis</b></td><td>5</td><td class="mono">device, value</td><td>decoded values over time, switching state, silent devices</td><td><a href="#" class="btn" style="min-height:28px;padding:3px 10px">Open ↗</a></td></tr>
          <tr><td><b>Eltako - Errors and bus health</b></td><td>9</td><td class="mono">bucket, measurement</td><td>wrong EEP, unconfigured addresses, repeated telegrams, weakest signal</td><td><a href="#" class="btn" style="min-height:28px;padding:3px 10px">Open ↗</a></td></tr>
          <tr><td><b>Eltako - Product and test inspector</b></td><td>11</td><td class="mono">search, address, eep, …</td><td>raw telegrams, in/out sequence, payloads of a selection</td><td><a href="#" class="btn" style="min-height:28px;padding:3px 10px">Open ↗</a></td></tr>
        </tbody>
      </table>
      <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em;margin-top:4px">PROPOSED EXTENSIONS <span class="chip info">new</span></div>
      <table style="width:100%;border-collapse:collapse">
        <thead><tr><th>Dashboard / panel</th><th>What it shows</th><th>Needs in the export</th></tr></thead>
        <tbody>
          <tr><td><b>Eltako - Buses &amp; radio</b> <span class="chip info">new</span></td><td>telegrams per bus vs. radio · per gateway of the same bus (FAM14 vs FGW14-USB) · bus load per position · actuators without HA sender</td><td>tags <code>bus</code> (bus group of the gateway), <code>link</code> (bus / radio), <code>gateway_type</code></td></tr>
          <tr><td><b>Eltako - Radio reception</b> <span class="chip info">new</span></td><td>dBm per device and gateway over time · repeater share · telegrams one gateway missed · saved survey spots</td><td>fields <code>rssi_dbm</code>, <code>rp_count</code> (exist) · measurement <code>eltako_reception_spots</code></td></tr>
          <tr><td><b>Eltako - Device tests</b> <span class="chip info">new</span></td><td>burst loss rate per run · actuator round-trip time · measured vs. configured cover travel times</td><td>measurement <code>eltako_tests</code> written at the end of each test</td></tr>
          <tr><td>Telegram overview › <b>Simulated vs. real</b> <span class="chip info">new panel</span></td><td>keeps simulator traffic out of the real figures</td><td>tag <code>simulated</code></td></tr>
          <tr><td>Device analysis › <b>link from every page</b></td><td>“in Grafana ↗” on rows of Statistics, Radio reception and Buses &amp; radio opens the dashboard with <code>var-device</code>/<code>var-address</code> preset</td><td>Grafana URL (Settings › Timeseries)</td></tr>
        </tbody>
      </table>
    </section>'''

STAT_ROWS = [
    ('FF-D0-10-32', '00-00-00-32', 'FSR14-2x - Aussenbel. West ' + TAG('actuator') + HINT('light.eltako_gw_0_00_00_00_32 = <b>on</b>'), 'M5-38-08', 'light', 'Erdgeschoss', '0', '86', '86 / 0', '17 min', '0.1 s / 3 h', '22:41:02', 'state on', ''),
    ('00-00-B0-32', '', 'FSR14-2x - Aussenbel. West ' + TAG('sender'), 'A5-38-08', 'light', 'Erdgeschoss', '0', '43', '0 / 43', '33 min', '1 s / 6 h', '22:41:02', 'command 1 · on yes', ''),
    ('05-3A-1D-AD', '', 'Humidity Temperature Sensor 05-3A-1D-AD' + HINT('sensor.eltako_81_0d_8a_8b_temperature = <b>23.2 °C</b>') + HINT('sensor.eltako_81_0d_8a_8b_humidity = <b>44.0 %</b>'), 'A5-04-02', 'sensor', 'Erdgeschoss', '0, 1', '312', '312 / 0', '9.2 min', '8.5 min / 21 min', '22:40:30', 'humidity 44.0 · temperature 23.2', ''),
    ('FE-F1-4A-2B', '', 'Button FE-F1-4A-2B' + HINT('binary_sensor.eltako_fe_c6_08_d1 = <b>off</b>'), 'F6-02-01', 'binary_sensor', 'Erdgeschoss', '0, 1', '118', '118 / 0', '24 min', '0.1 s / 9 h', '22:41:07', 'button A0 · pressed yes', ''),
    ('FF-D0-10-02', '00-00-00-02', 'FWG14MS - 00-00-00-02' + HINT('sensor.eltako_gw_0_00_00_00_02_temperature = <b>2.4 °C</b>'), 'A5-13-01', 'sensor', 'Erdgeschoss', '0', '2 870', '2 870 / 0', '1.0 min', '1.0 min / 1.1 min', '22:40:21', 'dawn 118 · temperature 2.4 · wind 0.8', ''),
    ('00-00-18-01', '', UNK + ' <button class="btn" style="min-height:26px;padding:2px 8px;font-size:12px">identify…</button>', 'F6-02-01?', '-', '-', '1', '4', '4 / 0', '14 min', '0.1 s / 31 min', '22:40:41', 'button B0 · pressed yes', 'background:#fff8ec'),
    ('FF-D0-20-A9', '00-00-00-29', 'FHK14 - Schlafen ' + TAG('actuator') + HINT('climate.eltako_gw_1_00_00_00_29 = <b>unknown</b>'), 'A5-10-06', 'climate', '1. Obergeschoss', '1', '0', '0 / 0', '–', '–', 'never', '–', 'background:#fde8e6'),
]
def srow(a, local, dev, eep, plat, area, gw, cnt, io, avg, mm, last, vals, cls):
    return (f'<tr style="{cls}"><td class="mono">{a}{HINT("bus " + local) if local else ""}</td><td>{dev}</td><td class="mono">{eep}</td><td>{plat}</td><td>{area}</td><td>{gw}</td>'
            f'<td>{cnt}</td><td>{io}</td><td>{avg}</td><td>{mm}</td><td class="mono">{last}</td><td style="font-size:12.5px">{vals}</td></tr>')

STAT_BODY = f'''    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <input type="search" aria-label="Filter" placeholder="Filter address, device, EEP, entity, area…" style="{INP};width:260px">
      <label style="font-size:13px;display:flex;gap:5px;align-items:center"><input type="checkbox"> only unknown</label>
      <span style="flex:1"></span><button class="btn">Refresh known devices</button><button class="btn">Export CSV</button>
    </div>
    {CARDS(KPI('139', 'Addresses seen'), KPI('138', 'Known', 'good'), KPI('1', 'Unknown', 'warn'), KPI('18 204', 'Bus messages', '', 'polling / discovery, no EnOcean address'), KPI('54 210', 'Telegrams'), KPI('38', 'Telegrams / min'), KPI('17 990', 'Filtered polling'), KPI('8 412', 'Log file', '', 'rotates after 7 d / 10 MB'), KPI('54 210', 'Timeseries export', 'good', 'InfluxDB bucket eltako'))}
    <div style="display:flex;gap:6px;flex-wrap:wrap">{TAG('RPSMessage 31 204')} {TAG('Regular4BSMessage 18 412')} {TAG('Regular1BSMessage 2 108')} {TAG('UTEMessage 2')}</div>
    <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
      <thead><tr><th>Address</th><th>Device / Entity</th><th>EEP</th><th>Platform</th><th>Area</th><th>GW</th><th>Count ▾</th><th>in / out</th><th>∅ interval</th><th>min / max</th><th>Last seen</th><th>Last values</th></tr></thead>
      <tbody>{''.join(srow(*r) for r in STAT_ROWS)}</tbody></table></section>
    <p class="muted" style="font-size:12px;margin:0">139 addresses. Click a column header to sort. Intervals describe the time between two telegrams of that address. GW lists every gateway the address was seen on (0 FAM14 EG · 1 FAM14 1.OG · 4 FAM14 2.OG, not connected).</p>
{GRAFANA}'''

page('XStatistics.dc.html', 'statistics', 'Statistics', 'Telegram statistics per EnOcean address incl. EEP and entity references',
     '', STAT_BODY, h=1500)

# ======================================================================= tests
FIELD = lambda label, control, help='': (f'<label style="display:flex;flex-direction:column;gap:4px;font-size:12.5px;color:#384656">{label}{control}'
                                         + (f'<span class="muted" style="font-size:11.5px">{help}</span>' if help else '') + '</label>')
GWS = lambda sel=0, wired=False: f'<select style="{SEL}">' + ''.join(
    f'<option{" selected" if i == sel else ""}>{i}: {n}</option>' for i, n in ([(0, 'FAM14'), (2, 'FGW14-USB')] if wired else [(0, 'FAM14'), (1, 'USB300'), (2, 'FGW14-USB')])) + '</select>'
CHK = lambda name, addr, hint, ok=True: (f'<label style="display:flex;gap:8px;align-items:flex-start;font-size:13px;padding:6px 8px;border:1px solid #eef1f5;border-radius:8px">'
                                        f'<input type="checkbox" {"checked" if ok else "disabled"}><span>{name} <span class="mono">{addr}</span>{HINT(hint)}</span></label>')
FC = lambda icon, title, desc, body: (f'<section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px"><h2 class="h3">{icon} {title}</h2>'
                                      f'<div class="muted" style="font-size:12.5px;margin-top:-6px">{desc}</div>{body}</section>')

TEST_BODY = f'''    {CARDS(KPI('3 / 3', 'Gateways', '', 'all connected'), KPI('{{stateLabel}}', 'Test state'), KPI('<span class="chip ok">successful</span>', 'Last result', '', 'actuator test'))}
    {FC('☑', 'Configuration check', 'Checks the configuration against everything the integration already knows - address classes, sender ids and base id ranges, duplicates, the models which answered on the bus, the taught-in senders of the memory images and the recorded activity. Sends nothing, changes nothing.',
        '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px">' + FIELD('Gateway', f'<select style="{SEL}"><option>all gateways</option><option>0: FAM14</option><option>1: USB300</option><option>2: FGW14-USB</option></select>', 'The check reads the configuration only - no telegram is sent, nothing is changed.') + '</div>'
        '<div style="display:flex;gap:10px;align-items:center"><button class="btn primary" onClick="{{runConfig}}">Check configuration</button><span class="muted" style="font-size:12px">Safe at any time, also while the bus is busy.</span></div>')}
    {FC('⇄', 'Actuator / teach-in test', "Switches every selected switch or light once and waits for its status telegram. An actuator only answers when the sender of Home Assistant is taught into it - this is the test for 'Home Assistant sends but nothing happens'. The round trip time comes along and shows an overloaded bus.",
        '<div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">' + FIELD('Gateway', GWS(0)) + FIELD('Command per device', f'<select style="{SEL}"><option>switch on, then off</option><option>switch off, then on</option><option>switch on only</option><option>switch off only</option></select>', 'Every command is confirmed by the actuator with a status telegram.') + FIELD('Answer timeout (s)', f'<input type="number" value="3" style="{INP}">', 'How long to wait for the status telegram of the actuator.') + FIELD('Pause (s)', f'<input type="number" value="1" style="{INP}">', 'Pause between two commands.') + '</div>'
        '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px">'
        + CHK('Kitchen ceiling', '00-00-00-03', 'light · sender 00-00-B0-03 (A5-38-08)') + CHK('Dining', '00-00-00-04', 'light · sender 00-00-B0-04 (A5-38-08)') + CHK('Terrace', '00-00-00-05', 'switch · sender 00-00-B0-05 (A5-38-08)')
        + CHK('Living room dimmer', '00-00-00-07', 'light · sender 00-00-B0-07 (A5-38-08)') + CHK('Garden', '00-00-00-0E', 'switch · sender 00-00-B0-0E (A5-38-08)') + CHK('Spare', '00-00-00-06', 'switch · sender <span class="chip bad">missing</span> – cannot be tested', False) + '</div>'
        '<div style="padding:10px 12px;border-radius:10px;background:#fff8ec;border:1px solid #f0b35a;font-size:13px"><b>! The actuators really switch</b><br>The actuators really switch. With the default sequence (ON, then OFF) every device ends up switched off.</div>'
        '<div><button class="btn primary" onClick="{{runActuator}}">Start actuator test</button></div>')}
    {FC('≈', 'Bus burst test', 'Sends a burst of test telegrams through gateway 1 and verifies that gateway 2 receives every single one. Checks the reliability of the link and whether the message delay is sufficient. Needs two connected gateways (like in the EnOcean Device Manager).',
        '<div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px">' + FIELD('Gateway 1 (sends)', GWS(0, True), 'Bus gateways only – 1 wireless gateway is not offered.') + FIELD('Gateway 2 (receives)', GWS(2, True)) + FIELD('Telegrams', f'<input type="number" value="44" style="{INP}">', 'One telegram per test address.') + FIELD('Delay (s)', f'<input type="number" value="0.01" style="{INP}">', 'Pause between two telegrams - too short and the bus drops some.') + FIELD('Runs', f'<input type="number" value="1" style="{INP}">') + '</div>'
        '<div style="display:flex;gap:10px;align-items:center"><button class="btn primary" onClick="{{runBurst}}">Start burst test</button><span class="muted" style="font-size:12px">FAM14 and FGW14-USB share bus 1 – exactly what this test needs.</span></div>')}
    {FC('▤', 'Cover travel time test', 'Drives the selected covers with a sequence of movement commands (e.g. up:25, pause:2, down:25), records their status telegrams and measures the real travel times - the base for configuring the runtime of an FSB actuator (time_closes / time_opens).',
        '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px">' + FIELD('Gateway', GWS(0)) + FIELD('Movement sequence', f'<input value="up:25,pause:2,down:25" class="mono" style="{INP}">', 'up / down / stop / pause with seconds, e.g. <code>up:25,pause:2,down:25</code>') + FIELD('Runs', f'<input type="number" value="1" style="{INP}">') + '</div>'
        '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px">' + CHK('Shutter south', '00-00-00-08', 'sender 00-00-B0-08 · opens 25 s / closes 25 s') + CHK('Shutter west', '00-00-00-09', 'sender 00-00-B0-09 · opens 25 s / closes 25 s') + '</div>'
        '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px">' + FIELD('Actuator addresses', f'<input placeholder="00-00-00-06, 00-00-00-07" class="mono" style="{INP}">', 'Overrides the selection above and also works for actuators which are not configured yet.') + FIELD('Sender addresses', f'<input placeholder="00-00-B0-06, 00-00-B0-07" class="mono" style="{INP}">', 'Paired by position with the actuator addresses. One sender for all is allowed.') + '</div>'
        '<div style="display:flex;gap:10px;align-items:center"><button class="btn primary" onClick="{{runCover}}">Start cover test</button><span class="muted" style="font-size:12px">The covers really move – make sure nobody is standing in the way.</span></div>')}
    <h2 style="margin:8px 0 0;font-size:18px;font-weight:500">&gt; Log</h2>
    <div style="display:flex;gap:10px;align-items:center">
      <sc-if value="{{{{running}}}}" hint-placeholder-val="{{{{false}}}}"><span class="chip info">{{{{testName}}}} is running</span><button class="btn" style="color:#b42318" onClick="{{{{stop}}}}">Stop</button></sc-if>
      <span class="muted" style="font-size:12px">{{{{lineCount}}}} line(s)</span><span style="flex:1"></span><button class="btn" style="min-height:30px;padding:4px 10px">Copy</button><button class="btn" style="min-height:30px;padding:4px 10px">Clear view</button>
    </div>
    <div class="mono" style="background:#0f1a2a;color:#d6e4f5;border-radius:10px;padding:10px 12px;max-height:220px;overflow:auto;line-height:1.6;font-size:12px">
      <sc-for list="{{{{log}}}}" as="l" hint-placeholder-count="6"><div style="{{{{l.st}}}}">{{{{l.t}}}}</div></sc-for>
    </div>
    <sc-if value="{{{{showResult}}}}" hint-placeholder-val="{{{{true}}}}">
      <div style="display:flex;gap:10px;align-items:center"><h2 style="margin:8px 0 0;font-size:18px;font-weight:500">✓ Result</h2><span class="chip ok" style="margin-top:8px">successful</span><span class="muted" style="font-size:12px;margin-top:8px">actuator test</span></div>
      {CARDS(KPI('5 / 5', 'Answered', 'good'), KPI('5', 'Devices', '', 'command: on_off'), KPI('0.41 s', 'Slowest answer', '', 'round trip command -> status telegram'))}
      <section class="card" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse">
        <thead><tr><th>Device</th><th>Platform</th><th>Sender</th><th>Command</th><th>Answer</th><th>Result</th></tr></thead>
        <tbody>
          <tr><td>Kitchen ceiling <span class="mono muted">00-00-00-03</span></td><td>light</td><td class="mono">00-00-B0-03</td><td>on</td><td>0.18 s</td><td><span class="chip ok">ok</span></td></tr>
          <tr><td>Kitchen ceiling <span class="mono muted">00-00-00-03</span></td><td>light</td><td class="mono">00-00-B0-03</td><td>off</td><td>0.17 s</td><td><span class="chip ok">ok</span></td></tr>
          <tr><td>Dining <span class="mono muted">00-00-00-04</span></td><td>light</td><td class="mono">00-00-B0-04</td><td>on</td><td>0.21 s</td><td><span class="chip ok">ok</span></td></tr>
          <tr><td>Living room dimmer <span class="mono muted">00-00-00-07</span></td><td>light</td><td class="mono">00-00-B0-07</td><td>on</td><td>0.41 s</td><td><span class="chip ok">ok</span></td></tr>
          <tr><td>Garden <span class="mono muted">00-00-00-0E</span></td><td>switch</td><td class="mono">00-00-B0-0E</td><td>on</td><td>0.19 s</td><td><span class="chip ok">ok</span></td></tr>
        </tbody></table></section>
    </sc-if>'''

TEST_JS = '''  constructor(p){ super(p); this.state = { running: null }; }
  renderVals() {
    const r = this.state.running, ok = 'color:#7fd18b', info = 'color:#9fb4cf', plain = '';
    const L = {
      actuator: [['Actuator test on gateway 0 (FAM14): 5 device(s), command on_off', info], ['  Kitchen ceiling (00-00-00-03) on: answered after 0.18 s', ok], ['  Kitchen ceiling (00-00-00-03) off: answered after 0.17 s', ok], ['  Dining (00-00-00-04) on: waiting for the status telegram …', plain]],
      burst: [['Burst test: 44 telegrams FAM14 -> FGW14-USB, delay 0.01 s, 1 run(s)', info], ['  run 1: sent 44 · received 44 · lost 0 · foreign 3', ok]],
      cover: [['Cover test on gateway 0 (FAM14): Shutter south, Shutter west · up:25,pause:2,down:25', info], ['  Shutter south up: reaction 0.3 s, end position after 22.4 s', ok], ['  Shutter west up: moving …', plain]],
      config: [['Configuration check: 3 gateways, 21 devices', info], ['  warning: Heating kitchen (00-00-00-0A) – HA sender A5-10-06 not in the memory image', 'color:#f3c46b'], ['  hint: Floor lamp (05-12-9A-10) never answered', 'color:#f3c46b'], ['Done: 0 errors, 1 warning, 1 hint', ok]]
    };
    const last = [['Actuator test on gateway 0 (FAM14): 5 device(s), command on_off', info], ['  Kitchen ceiling (00-00-00-03) on: answered after 0.18 s', ok], ['  Kitchen ceiling (00-00-00-03) off: answered after 0.17 s', ok], ['  Dining (00-00-00-04) on: answered after 0.21 s', ok], ['  Living room dimmer (00-00-00-07) on: answered after 0.41 s', ok], ['  Garden (00-00-00-0E) on: answered after 0.19 s', ok], ['Actuator test finished: 5 / 5 answered', ok]];
    const lines = (r ? L[r] : last).map(x => ({ t: x[0], st: x[1] }));
    const names = { actuator: 'Actuator / teach-in test', burst: 'Bus burst test', cover: 'Cover travel time test', config: 'Configuration check' };
    return { running: !!r, showResult: !r, testName: r ? names[r] : '', stateLabel: r ? 'running' : 'idle', log: lines, lineCount: String(lines.length),
      stop: () => this.setState({ running: null }), runActuator: () => this.setState({ running: 'actuator' }), runBurst: () => this.setState({ running: 'burst' }),
      runCover: () => this.setState({ running: 'cover' }), runConfig: () => this.setState({ running: 'config' }) };
  }'''

page('XTests.dc.html', 'tests', 'Tests', 'Functional device tests against the real hardware (link reliability, cover travel times)',
     '', TEST_BODY, TEST_JS, h=2100)
