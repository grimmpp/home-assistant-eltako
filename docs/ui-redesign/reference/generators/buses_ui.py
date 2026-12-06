# Buses & radio rebuilt on the PCT14 example data (EG, 1.OG, 2.OG). Exec'd last from pages.py.
import json as _j
exec(open('/home/claude/gen/usb300.py').read())
exec(open('/home/claude/gen/pct_data.py').read().split("if __name__ == '__main__':")[0])

for _i, (_f, _) in enumerate(PAGES):
    if _f == 'XGateways.dc.html':
        del PAGES[_i]
        break

BUS_STATE = {'EG': ('connected', 'ok', 'EnOcean Gateway - fam14 (Id: 0)', '/dev/ttyUSB0', '31 / min'),
             '1.OG': ('connected', 'ok', 'FAM14 FF-D0-20-80 - fam14 (Id: 1)', '/dev/ttyUSB1', '24 / min'),
             '2.OG': ('not connected', 'bad', 'FAM14 FF-D0-30-00 - fam14 (Id: 4)', '/dev/ttyUSB-imported-4', '–')}
HA_SENDER = {'EG': 'taught', '1.OG': 'missing', '2.OG': 'unknown'}

def mkey(bi, a):
    return f'b{bi}_{a}'

def tile(bi, m):
    k = mkey(bi, m['addr'])
    pos = str(m['addr']) if m['rng'] == 1 else f"{m['addr']}–{m['addr'] + m['rng'] - 1}"
    w = 2 if m['rng'] >= 16 else 1
    if m.get('gateway'):
        sub = 'bus gateway module' if m['name'] == 'FGW14' else 'telegram duplicator'
    elif m['name'] == 'FD2G14':
        sub = '16 DALI groups'
    elif m['name'] == 'FWG14MS':
        sub = 'weather station'
    else:
        labels = [c['label'] for c in m['channels'] if c['label']]
        sub = ' · '.join(labels) if labels else f"{m['rng']} channel{'s' if m['rng'] > 1 else ''}"
    dot = ''
    if not m.get('gateway') and m['name'] not in ('FWG14MS',):
        st = HA_SENDER[BUSES[bi]['floor']]
        col = {'taught': '#2e8540', 'missing': '#e09a2b', 'unknown': '#9aa6b5'}[st]
        dot = f'<span style="width:8px;height:8px;border-radius:50%;background:{col};display:inline-block"></span>'
    gwtag = '<span class="chip grey" style="font-size:10px;padding:1px 6px">gateway</span>' if m.get('gateway') else ''
    return (f'<button onClick="{{{{sel_{k}}}}}" style="{{{{st_{k}}}}};flex:{w} 1 0;min-width:{78 * w}px;text-align:left;font:inherit;cursor:pointer;border-radius:8px;padding:7px 8px;display:flex;flex-direction:column;gap:2px">'
            f'<span style="display:flex;align-items:center;gap:5px;font-size:11px" class="muted"><span class="mono" style="font-size:11px">{pos}</span>{gwtag}<span style="margin-left:auto">{dot}</span></span>'
            f'<b style="font-size:12.5px">{m["name"]}</b><span class="muted" style="font-size:11px;line-height:1.3">{sub}</span></button>')

def kf_short(kf):
    return {'DIRECTION_PUSH_BUTTON_TOP_ON': 'direction push button', 'FOUR_FOLD_PUSH_BUTTON': 'four-fold push button',
            'HUMIDITY_TEMPERATURE_SENSOR_ACCORDING_TO_EEP_A5_04_02': 'humidity/temperature sensor (A5-04-02)'}.get(kf, kf)

# ---------------------------------------------------------------- data for the script
MOD = {}
for bi, b in enumerate(BUSES):
    for m in b['modules']:
        k = mkey(bi, m['addr'])
        pos = str(m['addr']) if m['rng'] == 1 else f"{m['addr']}–{m['addr'] + m['rng'] - 1}"
        cat = CATALOG.get(m['name'])
        if m.get('gateway'):
            note = ('Second bus gateway module on this bus. The PCT14 import skips it (one export = one bus = one gateway); it can be set up as an additional gateway.'
                    if m['name'] == 'FGW14' else 'Telegram duplicator on this bus. Not a gateway for Home Assistant – skipped by the import.')
        elif m['name'] == 'FD2G14':
            note = 'DALI gateway: 16 groups become 16 lights (A5-38-08).'
        elif m['name'] == 'FWG14MS':
            note = 'Weather station gateway: becomes a sensor (A5-13-01).'
        else:
            note = f"{cat[2]} actuator · {cat[0]} · {cat[1]}"
        rows = []
        if not m.get('gateway') and m['name'] != 'FWG14MS':
            chans = m['channels'] if m['name'] != 'FD2G14' else m['channels'][:4]
            for c in chans:
                ss = '; '.join(f"{s['id']} – {kf_short(s['kf'])}" for s in c['senders']) or '–'
                rows.append({'ch': str(c['ch']), 'addr': c['address'], 'name': c['label'] or c['name'], 'ha': c['sender'], 'senders': ss})
        MOD[k] = {'bus': b['floor'], 'pos': pos, 'prod': m['name'], 'desc': m['desc'], 'note': note, 'sw': f"software {m['sw']}",
                  'rows': rows, 'more': (f"+ 12 more groups ({m['channels'][4]['address']} … {m['channels'][-1]['address']})" if m['name'] == 'FD2G14' else '')}

# ---------------------------------------------------------------- markup per bus
def bus_section(bi, b):
    st, cls, gwname, port, rate = BUS_STATE[b['floor']]
    rail = ''.join(tile(bi, m) for m in b['modules'])
    sens_rows = ''.join(
        f'<tr><td class="mono">{s["id"]}</td><td>Humidity / temperature sensor<span class="muted" style="display:block;font-size:11.5px">A5-04-02 · from FHK14 memory</span></td>'
        f'<td>{", ".join(t.replace("FHK14 ", "") for t in s["targets"])}{" <span class=&quot;chip warn&quot;></span>" if False else ""}'
        + (f'<span class="chip info" style="margin-left:4px">controls {len(s["targets"])} heating actuators</span>' if len(s['targets']) > 1 else '') + '</td>'
        f'<td>{"<span class=\'chip ok\'>FAM14 ✓</span>" if st == "connected" else "<span class=\'chip grey\'>FAM14 –</span>"} <span class="chip {"ok" if dbm_for(s["id"], b["floor"]) > -80 else "warn"}">USB300 {dbm_for(s["id"], b["floor"])} dBm</span></td></tr>'
        for s in b['sensors'])
    btn_rows = ''.join(
        f'<tr><td class="mono">{s["id"]}</td><td>{kf_short(s["kf"]).capitalize()}<span class="muted" style="display:block;font-size:11.5px">F6-02-01</span></td>'
        f'<td style="font-size:12.5px">{", ".join(s["targets"])}</td>'
        f'<td>{"<span class=\'chip ok\'>FAM14 ✓</span>" if st == "connected" else "<span class=\'chip grey\'>FAM14 –</span>"} <span class="chip {"ok" if dbm_for(s["id"], b["floor"]) > -80 else "warn"}">USB300 {dbm_for(s["id"], b["floor"])} dBm</span></td></tr>'
        for s in b['buttons'])
    unk = ''.join(f'<div style="display:flex;gap:10px;align-items:center;padding:8px 12px;border-radius:10px;background:#fff8ec;border:1px solid #f0b35a;font-size:13px"><span style="flex:1"><b class="mono">{u["id"]}</b> is taught into <b>{u["module"]}</b> ({kf_short(u["kf"])}), but its address class is unknown – it was not imported.</span><a href="WizardSender.dc.html" class="btn" style="min-height:30px;padding:4px 10px">Identify</a></div>' for u in b['unknown'])
    gw_extra = ''.join(
        f'<div class="card" style="padding:10px 12px;display:flex;flex-direction:column;gap:4px;background:#fbfcfe"><span style="display:flex;gap:8px;align-items:center"><span class="chip grey">on the bus · pos {m["addr"]}</span><b>{m["name"]}</b></span>'
        f'<span style="font-size:12.5px">{"Bus gateway module – skipped by the PCT14 import" if m["name"] == "FGW14" else "Telegram duplicator – not a gateway for Home Assistant"}</span>'
        + ('<span><a href="WizardBusGateway.dc.html" class="btn" style="min-height:28px;padding:3px 10px;font-size:12px">Set up as gateway …</a></span>' if m['name'] == 'FGW14' else '') + '</div>'
        for m in b['modules'] if m.get('gateway'))
    hs = HA_SENDER[b['floor']]
    sender_note = {'taught': '<span class="chip ok">HA senders taught in</span>', 'missing': '<span class="chip warn">HA senders not taught in – Home Assistant cannot switch yet</span>', 'unknown': '<span class="chip grey">unknown until the FAM14 is connected</span>'}[hs]
    return f'''      <sc-if value="{{{{isB{bi}}}}}" hint-placeholder-val="{{{{{'true' if bi == 0 else 'false'}}}}}">
        <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px;border-left:4px solid {'#1d5aa6' if st == 'connected' else '#9aa6b5'}">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h2 class="h3" style="font-size:16px">Bus {b['floor']}</h2><span class="chip info">RS485 · series 14</span><span class="chip {cls}">{st}</span>
            <span class="muted" style="font-size:12px">from {b['file']} · {len(b['modules'])} modules · {b['total']} devices</span>
            <span style="margin-left:auto;display:flex;gap:8px">{'<a href="WizardGateway.dc.html" class="btn">Scan bus &amp; read memories</a><a href="WizardBus.dc.html" class="btn">Teach in HA senders</a>' if st == 'connected' else '<button class="btn primary">Connect gateway …</button>'}</span></div>
          <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">GATEWAYS ON THIS BUS</div>
          <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px">
            <div class="card" style="padding:10px 12px;display:flex;flex-direction:column;gap:4px;border-color:{'#9fd3ad' if st == 'connected' else '#f3b7b0'}"><span style="display:flex;gap:8px;align-items:center"><span class="chip {cls}">{st}</span><b>FAM14</b></span><span style="font-size:12.5px">{gwname}</span><span class="mono muted" style="font-size:11.5px">{port} · ESP2 · base ID {b['base']}</span><span class="muted" style="font-size:11.5px">bus master · receives radio · {rate}</span></div>
{gw_extra}
          </div>
          <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><span class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">MODULES BY BUS ADDRESS</span>{sender_note}</div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;background:repeating-linear-gradient(0deg,#eef1f5 0 6px,#e6eaf0 6px 12px);padding:8px;border-radius:10px;border:1px solid #dce2ea">
            {rail}
          </div>
          <div class="muted" style="font-size:12px">Click a module for its channels and the senders taught into it. HA senders follow the PCT14 rule <span class="mono">00-00-B0-</span> + bus address.</div>
        </section>
        <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:10px;border-left:4px solid #7a5bbf">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h2 class="h3" style="font-size:16px">Wireless around bus {b['floor']}</h2><span class="chip" style="background:#f0ebfa;color:#5b3fa3">868 MHz radio</span>
            <span class="muted" style="font-size:12px">found in the memories of the bus actuators · {len(b['sensors'])} sensors · {len(b['buttons'])} push buttons · heard by the FAM14 (no dBm) and the USB300 (dBm)</span></div>
          <table style="width:100%;border-collapse:collapse">
            <thead><tr><th>Address</th><th>Sensor</th><th>Taught into (rooms)</th><th>Heard by</th></tr></thead>
            <tbody>{sens_rows}</tbody>
          </table>
          <table style="width:100%;border-collapse:collapse">
            <thead><tr><th>Address</th><th>Push button</th><th>Switches directly</th><th>Heard by</th></tr></thead>
            <tbody>{btn_rows}</tbody>
          </table>
          {unk}
        </section>
      </sc-if>'''

TOTAL = sum(b['total'] for b in BUSES)
TOPO = '''<svg viewBox="0 0 980 280" role="img" aria-label="Home Assistant reaches three buses through one FAM14 each and the wireless devices through the FAM14s and a USB300" style="width:100%;height:auto;display:block">
          <defs><marker id="ar2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#8a97a8"/></marker></defs>
          <rect x="16" y="90" width="150" height="50" rx="10" fill="#e6eef8" stroke="#1d5aa6"/><text x="91" y="120" text-anchor="middle" font-size="14" font-weight="500" fill="#1d5aa6">Home Assistant</text>
          <g fill="none" stroke="#8a97a8" stroke-width="1.25"><path d="M166 105 H220 V45 H272" marker-end="url(#ar2)"/><path d="M166 115 H272" marker-end="url(#ar2)"/><path d="M166 125 H220 V185 H272" marker-end="url(#ar2)" stroke-dasharray="5 4"/></g>
          <text x="226" y="38" font-size="11" fill="#5b6878">USB0</text><text x="226" y="110" font-size="11" fill="#5b6878">USB1</text><text x="226" y="202" font-size="11" fill="#b42318">not connected</text>
          <path d="M91 140 V245 H272" fill="none" stroke="#8a97a8" stroke-width="1.25" marker-end="url(#ar2)"/><text x="180" y="240" font-size="11" fill="#5b6878">USB2</text>
          <rect x="274" y="225" width="150" height="40" rx="8" fill="#fff" stroke="#7a5bbf"/><text x="349" y="243" text-anchor="middle" font-size="13" font-weight="500" fill="#1f2a37">USB300</text><text x="349" y="257" text-anchor="middle" font-size="11" fill="#5b6878">radio only · ESP3 · dBm</text>
          <path d="M424 245 C600 262 840 230 882 150" fill="none" stroke="#7a5bbf" stroke-width="1.6" stroke-dasharray="4 4"/>
          <g font-size="13" fill="#1f2a37">
            <rect x="274" y="25" width="150" height="40" rx="8" fill="#fff" stroke="#9aa6b5"/><text x="349" y="43" text-anchor="middle" font-weight="500">FAM14 EG</text><text x="349" y="57" text-anchor="middle" font-size="11" fill="#5b6878">FF-D0-10-00</text>
            <rect x="274" y="95" width="150" height="40" rx="8" fill="#fff" stroke="#9aa6b5"/><text x="349" y="113" text-anchor="middle" font-weight="500">FAM14 1.OG</text><text x="349" y="127" text-anchor="middle" font-size="11" fill="#5b6878">FF-D0-20-80</text>
            <rect x="274" y="165" width="150" height="40" rx="8" fill="#fff" stroke="#c9a3a0" stroke-dasharray="4 3"/><text x="349" y="183" text-anchor="middle" font-weight="500">FAM14 2.OG</text><text x="349" y="197" text-anchor="middle" font-size="11" fill="#5b6878">FF-D0-30-00</text>
          </g>
          <g stroke="#1d5aa6" stroke-width="3"><path d="M424 45 H470"/><path d="M424 115 H470"/><path d="M424 185 H470" stroke="#9aa6b5"/></g>
          <g font-size="12" fill="#1f2a37">
            <rect x="470" y="22" width="250" height="46" rx="9" fill="#1d5aa6" fill-opacity=".08" stroke="#1d5aa6"/><text x="595" y="41" text-anchor="middle" font-weight="500" font-size="13">Bus EG · 18 modules</text><text x="595" y="58" text-anchor="middle" font-size="11" fill="#384656">FGW14 · FWG14MS · FTD14 · 2 FD2G14 · 6 FHK14 · 4 FSB14 · 3 FSR14-2x</text>
            <rect x="470" y="92" width="250" height="46" rx="9" fill="#1d5aa6" fill-opacity=".08" stroke="#1d5aa6"/><text x="595" y="111" text-anchor="middle" font-weight="500" font-size="13">Bus 1.OG · 22 modules</text><text x="595" y="128" text-anchor="middle" font-size="11" fill="#384656">FWG14MS · 2 FD2G14 · 8 FHK14 · 6 FSB14 · 3 FSR14-2x</text>
            <rect x="470" y="162" width="250" height="46" rx="9" fill="#9aa6b5" fill-opacity=".08" stroke="#9aa6b5"/><text x="595" y="181" text-anchor="middle" font-weight="500" font-size="13">Bus 2.OG · 20 modules</text><text x="595" y="198" text-anchor="middle" font-size="11" fill="#384656">FWG14MS · 2 FD2G14 · 4 FHK14 · 8 FSB14 · 3 FSR14-2x</text>
          </g>
          <g fill="none" stroke="#7a5bbf" stroke-width="1.3" stroke-dasharray="4 4"><path d="M720 45 C770 45 780 90 800 100"/><path d="M720 115 H800"/><path d="M720 185 C770 185 780 140 800 130"/></g>
          <rect x="800" y="80" width="164" height="70" rx="34" fill="#7a5bbf" fill-opacity=".08" stroke="#7a5bbf"/><text x="882" y="108" text-anchor="middle" font-size="14" font-weight="500" fill="#1f2a37">Wireless</text><text x="882" y="124" text-anchor="middle" font-size="11.5" fill="#384656">16 sensors · 10 buttons</text><text x="882" y="139" text-anchor="middle" font-size="11.5" fill="#384656">4 actuators</text>
        </svg>'''

def BTN(label, key):
    return f'<button role="tab" onClick="{{{{to_{key}}}}}" class="btn" style="{{{{tab_{key}}}}}">{label}</button>'

usb_rows = ''
for k, name, prod, kind, aid, snd, fl, dbm, ok, pl in USB_ACT:
    fb, se = EEP_OF[prod]
    usb_rows += (f'<tr><td><b>{name}</b></td><td>{prod}<span class="muted" style="display:block;font-size:11.5px">{kind} · feedback {fb}</span></td><td class="mono">{aid}</td><td class="mono">{snd}<span class="muted" style="display:block;font-size:11.5px">{se}</span></td><td>{fl}</td>'
                 + ('<td><span class="chip ok">taught in</span></td>' if ok else '<td><a href="WizardActuator.dc.html" class="chip warn" style="text-decoration:none">not taught in – teach in</a></td>')
                 + f'<td><span class="chip {"ok" if dbm > -80 else "warn"}">{dbm} dBm</span></td></tr>')
USB_SEC = f'''      <sc-if value="{{{{isUsb}}}}" hint-placeholder-val="{{{{false}}}}">
        <section class="card" style="padding:16px 18px;display:flex;flex-direction:column;gap:12px;border-left:4px solid #7a5bbf">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h2 class="h3" style="font-size:16px">USB300 · directly on Home Assistant</h2><span class="chip" style="background:#f0ebfa;color:#5b3fa3">radio only · ESP3</span><span class="chip ok">connected</span>
            <span style="margin-left:auto;display:flex;gap:8px"><a href="WizardActuator.dc.html" class="btn primary">+ Teach in wireless actuator</a><a href="XReception.dc.html" class="btn">Measure reception</a></span></div>
          <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px">
            <div class="card" style="padding:10px 12px"><div class="muted" style="font-size:12px">Gateway</div><b>{USB['name']}</b><div class="mono muted" style="font-size:11.5px">{USB['port']} · ESP3</div></div>
            <div class="card" style="padding:10px 12px"><div class="muted" style="font-size:12px">Base ID</div><b class="mono">{USB['base']}</b><div class="muted" style="font-size:11.5px">+01 … +04 used of 128</div></div>
            <div class="card" style="padding:10px 12px"><div class="muted" style="font-size:12px">Hears</div><b>30 transmitters</b><div class="muted" style="font-size:11.5px">all floors · −58 … −88 dBm</div></div>
            <div class="card" style="padding:10px 12px"><div class="muted" style="font-size:12px">Bus</div><b>none</b><div class="muted" style="font-size:11.5px">independent of the three FAM14</div></div>
          </div>
          <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">DECENTRAL ACTUATORS HOME ASSISTANT SWITCHES THROUGH THE USB300</div>
          <table style="width:100%;border-collapse:collapse">
            <thead><tr><th>Device</th><th>Product</th><th>Actuator ID</th><th>HA sender</th><th>Floor</th><th>Teach-in</th><th>Signal</th></tr></thead>
            <tbody>{usb_rows}</tbody>
          </table>
          <div style="padding:10px 12px;border-radius:10px;background:#f4f8fd;font-size:13px;line-height:1.5"><b>Why a separate radio gateway?</b> The wireless actuators are not on a bus. Home Assistant reaches them directly by radio with senders of the USB300’s base ID (<span class="mono">FF-80-12-01 … 04</span>). They keep working while a FAM14 is offline – the Dachfenster in the 2.OG is switchable although bus 2.OG is not connected. As an ESP3 gateway the USB300 also reports the signal strength of every sensor and push button.</div>
          <div style="display:flex;gap:10px;align-items:center;padding:8px 12px;border-radius:10px;background:#fff8ec;border:1px solid #f0b35a;font-size:13px"><span style="flex:1"><b>Gartensteckdose</b> (FSR61NP, −86 dBm) is set up but not taught in yet – and the signal is weak. Teach in, then check reception at its position.</span><a href="WizardActuator.dc.html" class="btn" style="min-height:30px;padding:4px 10px">Teach in</a></div>
        </section>
      </sc-if>
'''

BODY = f'''    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <div role="tablist" aria-label="Bus" style="display:flex;border:1px solid #c9d2de;border-radius:9px;padding:3px;gap:3px;background:#fff">
        {BTN('Bus EG · 61', 'b0')}{BTN('Bus 1.OG · 70', 'b1')}{BTN('Bus 2.OG · 66', 'b2')}{BTN('USB300 · 4 wireless actuators', 'usb')}{BTN('All devices as a list', 'list')}
      </div>
      <input type="search" aria-label="Filter" placeholder="Device, room, address" style="font:inherit;font-size:13px;padding:8px 10px;border:1px solid #c9d2de;border-radius:8px;width:220px">
      <span class="muted" style="font-size:12px;margin-left:auto"><span style="color:#2e8540">●</span> HA sender taught in &nbsp; <span style="color:#e09a2b">●</span> missing &nbsp; <span style="color:#9aa6b5">●</span> unknown</span>
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px">
      <div class="card" style="padding:12px 14px"><div class="muted" style="font-size:12px">buses</div><div style="font-size:22px;font-weight:500">3</div><div class="muted" style="font-size:11.5px">EG · 1.OG · 2.OG, one FAM14 each</div></div>
      <div class="card" style="padding:12px 14px;border-left:4px solid #e09a2b"><div class="muted" style="font-size:12px">gateways connected</div><div style="font-size:22px;font-weight:500">3/4</div><div class="muted" style="font-size:11.5px">3 × FAM14 + USB300 · 2.OG offline</div></div>
      <div class="card" style="padding:12px 14px"><div class="muted" style="font-size:12px">bus modules</div><div style="font-size:22px;font-weight:500">60</div><div class="muted" style="font-size:11.5px">171 channels · 3 FGW14 + 3 FTD14 skipped</div></div>
      <div class="card" style="padding:12px 14px"><div class="muted" style="font-size:12px">wireless</div><div style="font-size:22px;font-weight:500">30</div><div class="muted" style="font-size:11.5px">16 sensors · 10 buttons · 4 actuators</div></div>
      <div class="card" style="padding:12px 14px;border-left:4px solid #e09a2b"><div class="muted" style="font-size:12px">need attention</div><div style="font-size:22px;font-weight:500">4</div><div class="muted" style="font-size:11.5px">2.OG offline · 1.OG senders · 00-00-18-01 · Gartensteckdose</div></div>
    </div>
    <section class="card" style="padding:12px 16px">
        {TOPO}
    </section>
    <div style="display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap">
      <div style="flex:999 1 640px;min-width:0;display:flex;flex-direction:column;gap:16px">
{''.join(bus_section(bi, b) for bi, b in enumerate(BUSES))}
{USB_SEC}
        <sc-if value="{{{{isList}}}}" hint-placeholder-val="{{{{false}}}}">
          <section class="card" style="overflow-x:auto">
            <table style="width:100%;border-collapse:collapse">
              <thead><tr><th>Device</th><th>Module</th><th>Address</th><th>Connection</th><th>Platform · EEP</th><th>HA sender</th></tr></thead>
              <tbody>
                <tr><td>FHK14 - Flur</td><td>FHK14</td><td class="mono">00-00-00-24</td><td><span class="chip info">Bus EG · 36</span></td><td>climate · <span class="mono">A5-10-06</span></td><td class="mono">00-00-B0-24 ✓</td></tr>
                <tr><td>FSB14 - R1</td><td>FSB14</td><td class="mono">00-00-00-2A</td><td><span class="chip info">Bus EG · 42</span></td><td>cover · <span class="mono">G5-3F-7F</span></td><td class="mono">00-00-B0-2A ✓</td></tr>
                <tr><td>FSR14-2x - Aussenbel. West</td><td>FSR14-2x</td><td class="mono">00-00-00-32</td><td><span class="chip info">Bus EG · 50</span></td><td>light · <span class="mono">M5-38-08</span></td><td class="mono">00-00-B0-32 ✓</td></tr>
                <tr><td>FD2G14 - 00-00-00-04 (1/16)</td><td>FD2G14</td><td class="mono">00-00-00-04</td><td><span class="chip info">Bus 1.OG · 4</span></td><td>light · <span class="mono">A5-38-08</span></td><td><span class="chip warn">missing</span></td></tr>
                <tr><td>FHK14 - Schlafen</td><td>FHK14</td><td class="mono">00-00-00-29</td><td><span class="chip info">Bus 1.OG · 41</span></td><td>climate · <span class="mono">A5-10-06</span></td><td><span class="chip warn">missing</span></td></tr>
                <tr><td>FSB14 - Kippfenster WC</td><td>FSB14</td><td class="mono">00-00-00-36</td><td><span class="chip grey">Bus 2.OG · 54</span></td><td>cover · <span class="mono">G5-3F-7F</span></td><td class="muted">unknown</td></tr>
                <tr><td>Humidity Temperature Sensor 05-3A-1D-AD</td><td>–</td><td class="mono">05-3A-1D-AD</td><td><span class="chip" style="background:#f0ebfa;color:#5b3fa3">wireless</span></td><td>sensor · <span class="mono">A5-04-02</span></td><td class="muted">– (sensor)</td></tr>
                <tr><td>Terrasse</td><td>FSR61NP-230V</td><td class="mono">05-12-9A-10</td><td><span class="chip" style="background:#f0ebfa;color:#5b3fa3">wireless · USB300</span></td><td>light · <span class="mono">M5-38-08</span></td><td class="mono">FF-80-12-01 ✓</td></tr>
                <tr><td>Dachfenster</td><td>FSB61NP-230V</td><td class="mono">05-2C-11-80</td><td><span class="chip" style="background:#f0ebfa;color:#5b3fa3">wireless · USB300</span></td><td>cover · <span class="mono">G5-3F-7F</span></td><td class="mono">FF-80-12-03 ✓</td></tr>
                <tr><td>Button FE-F1-4A-2B</td><td>–</td><td class="mono">FE-F1-4A-2B</td><td><span class="chip" style="background:#f0ebfa;color:#5b3fa3">wireless</span></td><td>binary_sensor · <span class="mono">F6-02-01</span></td><td class="muted">– (sensor)</td></tr>
              </tbody>
            </table>
          </section>
          <p class="muted" style="font-size:12px;margin:0">201 devices in total (61 EG · 70 1.OG · 66 2.OG from PCT14 + 4 wireless actuators on the USB300).</p>
        </sc-if>
      </div>
      <sc-if value="{{{{notUsb}}}}" hint-placeholder-val="{{{{true}}}}">
      <aside class="card" style="flex:1 1 300px;max-width:400px;padding:16px 18px;display:flex;flex-direction:column;gap:8px;position:sticky;top:16px">
        <div class="muted" style="font-size:12px">BUS {{{{mBus}}}} · ADDRESS <span class="mono">{{{{mPos}}}}</span> · {{{{mSw}}}}</div>
        <h2 class="h3" style="font-size:17px">{{{{mProd}}}} <span class="muted" style="font-weight:400">{{{{mDesc}}}}</span></h2>
        <div class="muted" style="font-size:12.5px">{{{{mNote}}}}</div>
        <sc-if value="{{{{hasRows}}}}" hint-placeholder-val="{{{{true}}}}">
          <table style="width:100%;border-collapse:collapse">
            <thead><tr><th>Ch</th><th>Name</th><th>HA sender</th></tr></thead>
            <tbody><sc-for list="{{{{mRows}}}}" as="r" hint-placeholder-count="2"><tr><td class="mono">{{{{r.ch}}}}</td><td>{{{{r.name}}}}<span class="mono muted" style="display:block;font-size:11px">{{{{r.addr}}}}</span><span class="muted" style="display:block;font-size:11.5px">{{{{r.senders}}}}</span></td><td class="mono" style="font-size:12px">{{{{r.ha}}}}</td></tr></sc-for></tbody>
          </table>
          <div class="muted" style="font-size:12px">{{{{mMore}}}}</div>
        </sc-if>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><a href="WizardBus.dc.html" class="btn">Teach in HA sender</a><button class="btn">Read memory</button></div>
      </aside>
      </sc-if>
    </div>'''

KEYS = list(MOD.keys())
JS = '''  constructor(p){ super(p); this.state = { tab: 'b0', sel: 'b0_36' }; }
  renderVals() {
    const M = ''' + _j.dumps(MOD, ensure_ascii=False) + ''';
    const s = this.state, v = {}, on = 'background:#e6eef8;border:2px solid #1d5aa6', off = 'background:#fff;border:1px solid #c9d2de';
    Object.keys(M).forEach(k => { v['sel_' + k] = () => this.setState({ sel: k }); v['st_' + k] = s.sel === k ? on : off; });
    const tabOn = 'border:0;background:#1d5aa6;color:#fff', tabOff = 'border:0';
    ['b0', 'b1', 'b2', 'usb', 'list'].forEach(t => { v['to_' + t] = () => this.setState({ tab: t, sel: (t === 'list' || t === 'usb') ? s.sel : t + '_36' }); v['tab_' + t] = s.tab === t ? tabOn : tabOff; });
    const m = M[s.sel] || M.b0_36;
    return Object.assign(v, { isB0: s.tab === 'b0', isB1: s.tab === 'b1', isB2: s.tab === 'b2', isList: s.tab === 'list', isUsb: s.tab === 'usb', notUsb: s.tab !== 'usb',
      mBus: m.bus, mPos: m.pos, mProd: m.prod, mDesc: m.desc, mNote: m.note, mSw: m.sw, mRows: m.rows, hasRows: m.rows.length > 0, mMore: m.more });
  }'''

page('XGateways.dc.html', 'gateways', 'Buses & radio', 'Which devices share a bus, which are wireless – and through which gateways Home Assistant reaches them',
     '<a href="WizardPct14.dc.html" class="btn">Import PCT14 …</a><a href="WizardStart.dc.html" class="btn primary">+ Add</a>', BODY, JS, h=1700)
