# Simple view with ALL 197 devices of the PCT14 example (EG, 1.OG, 2.OG), grouped by floor and kind.
import json, re
exec(open('/home/claude/gen/pct_data.py').read().split("if __name__ == '__main__':")[0])
exec(open('/home/claude/gen/usb300.py').read())

F = '/home/claude/design/project/Main.dc.html'
s = open(F).read()

FLOOR = {'EG': ('eg', 'Erdgeschoss', 0, 'ok'), '1.OG': ('og1', '1. Obergeschoss', 1, 'sender'), '2.OG': ('og2', '2. Obergeschoss', 4, 'offline')}
KIND_OF = {'FHK14': 'heat', 'FSB14': 'cover', 'FSR14-2x': 'light', 'FD2G14': 'dali', 'FWG14MS': 'weather'}
GROUPS = [('heat', 'Heating'), ('cover', 'Shutters'), ('light', 'Lights'), ('dali', 'DALI groups'), ('weather', 'Weather'), ('sensor', 'Sensors'), ('button', 'Push buttons')]

def slug(x):
    return re.sub(r'[^0-9a-z]+', '_', x.lower()).strip('_')

DEV = {}
ORDER = {}
for b in BUSES:
    fk, fname, gw, mode = FLOOR[b['floor']]
    # room temperature per heating actuator from the sensor taught into it
    temp_for = {}
    for i, sn in enumerate(b['sensors']):
        for t in sn['targets']:
            temp_for[t.replace('FHK14 ', '')] = (sn['id'], round(19.5 + (int(sn['id'][-2:], 16) % 30) / 10, 1))
    for e in b['entities']:
        kind = KIND_OF[e['module']]
        a = e['address']; idx = f"{fk}_{a[-2:].lower()}"
        name = e['name']
        nice = name.split(' - ', 1)[1] if ' - ' in name else name
        plat = e['platform']
        ent = f"{plat}.eltako_gw_{gw}_{a.replace('-', '_').lower()}"
        d = dict(id=idx, floor=b['floor'], room=fname, kind=kind, name=nice, full=name, product=f"{e['module']} · bus {b['floor']} · address {e['pos']}",
                 address=a, ext=f"{b['base'][:9]}{'%02X' % ((int(b['base'][-2:], 16) + e['pos']) % 256)}", eep=e['eep'], plat=plat, ent=ent, gw=gw, mode=mode,
                 sender='00-00-B0-%02X' % (e['pos'] % 128), file=b['file'])
        if kind == 'heat':
            sid, t = temp_for.get(nice, (None, 20.0))
            d['temp'] = t; d['target'] = 21.0 if nice not in ('Bad',) else 23.0; d['sensor'] = sid
        if kind == 'dali':
            d['name'] = f"DALI group {int(name.split('(')[1].split('/')[0])}"
            d['product'] = f"FD2G14 · bus {b['floor']} · address {e['pos']}"
        DEV[idx] = d
        ORDER.setdefault(f"{fk}_{kind}", []).append(idx)
    for sn in b['sensors']:
        idx = f"{fk}_s_{slug(sn['id'])}"
        rooms = [t.replace('FHK14 ', '') for t in sn['targets']]
        val = round(19.5 + (int(sn['id'][-2:], 16) % 30) / 10, 1)
        DEV[idx] = dict(id=idx, floor=b['floor'], room=fname, kind='sensor', name=f"Humidity Temperature Sensor {sn['id']}", product=f"wireless · in {', '.join(rooms)}",
                        address=sn['id'], eep='A5-04-02', plat='sensor', ent=f"sensor.eltako_{slug(sn['id'])}_temperature", mode=mode, temp=val, hum=40 + int(sn['id'][-2:], 16) % 20,
                        targets=rooms, file=b['file'])
        ORDER.setdefault(f"{fk}_sensor", []).append(idx)
    for bt in b['buttons']:
        idx = f"{fk}_b_{slug(bt['id'])}"
        kfn = 'Direction push button' if 'DIRECTION' in bt['kf'] else 'Four-fold push button'
        DEV[idx] = dict(id=idx, floor=b['floor'], room=fname, kind='button', name=f"Button {bt['id']}", product=f"{kfn} · wireless", address=bt['id'], eep='F6-02-01',
                        plat='binary_sensor', ent=f"binary_sensor.eltako_{slug(bt['id'])}", mode=mode, targets=bt['targets'], file=b['file'])
        ORDER.setdefault(f"{fk}_button", []).append(idx)
    # weather station name
for k, d in DEV.items():
    if d['kind'] == 'weather':
        d['name'] = 'Weather station'; d['temp'] = 2.4

fk_of = {'EG': 'eg', '1.OG': 'og1', '2.OG': 'og2'}
for k, name, prod, kind, aid, snd, fl, dbm, ok, pl in USB_ACT:
    fb, se = EEP_OF[prod]
    idx = fk_of[fl] + '_' + k
    DEV[idx] = dict(id=idx, floor=fl, room=FLOOR[fl][1], kind=kind, name=name, full=name, product=f"{prod} · wireless via USB300", address=aid, eep=fb, plat='light' if kind == 'light' else 'cover',
                    ent=f"{'light' if kind == 'light' else 'cover'}.eltako_{aid.replace('-', '_').lower()}", gw=2, mode='ok' if ok else 'sender', sender=snd, wireless=True, dbm=dbm, file='set up in the web UI (USB300)')
    ORDER.setdefault(f"{fk_of[fl]}_{kind}", []).append(idx)
COUNT = {g: sum(1 for d in DEV.values() if d['kind'] == g) for g, _ in GROUPS}
assert len(DEV) == 201, len(DEV)

GEAR = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/></svg>'
HOME = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h6v-5h2v5h6V10"/></svg>'

CARD = f'''<div class="dev" style="{{{{d.border}}}}">
              <div style="display:flex;justify-content:space-between;gap:6px"><div style="min-width:0"><div style="font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="{{{{d.full}}}}">{{{{d.name}}}}</div><div class="muted" style="font-size:12px">{{{{d.product}}}}</div></div>
                <div style="display:flex;gap:2px;align-items:flex-start;flex:none"><span class="chip" style="{{{{d.chipStyle}}}}">{{{{d.chip}}}}</span><button class="ib" data-dev="{{{{d.id}}}}" onClick="{{{{openCfg}}}}" title="Settings" aria-label="Settings">{GEAR}</button><button class="ib" data-dev="{{{{d.id}}}}" onClick="{{{{openHa}}}}" title="Open in Home Assistant" aria-label="Open in Home Assistant">{HOME}</button></div></div>
              <sc-if value="{{{{d.isLight}}}}" hint-placeholder-val="{{{{false}}}}"><button class="btn" data-dev="{{{{d.id}}}}" onClick="{{{{toggle}}}}" style="justify-content:center;{{{{d.ctlStyle}}}}">{{{{d.btn}}}}</button></sc-if>
              <sc-if value="{{{{d.isCover}}}}" hint-placeholder-val="{{{{false}}}}"><div style="display:flex;gap:6px;{{{{d.ctlStyle}}}}"><button class="btn" data-dev="{{{{d.id}}}}" data-cmd="up" onClick="{{{{cover}}}}" style="flex:1;justify-content:center">Up</button><button class="btn" data-dev="{{{{d.id}}}}" data-cmd="stop" onClick="{{{{cover}}}}" style="flex:1;justify-content:center">Stop</button><button class="btn" data-dev="{{{{d.id}}}}" data-cmd="down" onClick="{{{{cover}}}}" style="flex:1;justify-content:center">Down</button></div></sc-if>
              <sc-if value="{{{{d.isHeat}}}}" hint-placeholder-val="{{{{false}}}}"><div style="display:flex;gap:6px;align-items:center;{{{{d.ctlStyle}}}}"><button class="btn" data-dev="{{{{d.id}}}}" data-cmd="-" onClick="{{{{heat}}}}" style="width:40px;justify-content:center">−</button><span style="flex:1;text-align:center;font-size:14px">target <b>{{{{d.target}}}}</b></span><button class="btn" data-dev="{{{{d.id}}}}" data-cmd="+" onClick="{{{{heat}}}}" style="width:40px;justify-content:center">+</button></div></sc-if>
              <div class="muted" style="font-size:12px;{{{{d.lineStyle}}}}">{{{{d.line}}}}</div>
            </div>'''

def group_html(fk, g, label):
    key = f"{fk}_{g}"
    if key not in ORDER:
        return ''
    n = len(ORDER[key])
    collapse = g == 'dali'
    head = (f'<div style="display:flex;align-items:center;gap:10px;margin-top:4px"><h3 style="margin:0;font-size:13px;font-weight:500;color:#384656;letter-spacing:.02em">{label.upper()} · {{{{n_{key}}}}}</h3>'
            + (f'<button class="btn" onClick="{{{{tg_{key}}}}}" style="min-height:28px;padding:3px 10px;font-size:12px">{{{{lbl_{key}}}}}</button><span class="muted" style="font-size:12px">2 × FD2G14 – most groups are not used</span>' if collapse else '') + '</div>')
    return f'''          <sc-if value="{{{{has_{key}}}}}" hint-placeholder-val="{{{{true}}}}">
          {head}
          <sc-if value="{{{{show_{key}}}}}" hint-placeholder-val="{{{{{'false' if collapse else 'true'}}}}}">
          <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px">
            <sc-for list="{{{{L_{key}}}}}" as="d" hint-placeholder-count="3">{CARD}</sc-for>
          </div>
          </sc-if>
          </sc-if>
'''

BANNER = {
    'og1': '<div style="display:flex;gap:10px;align-items:center;padding:10px 14px;border-radius:12px;border:1px solid #f0b35a;background:#fff8ec;font-size:14px"><span style="flex:1"><b>Home Assistant cannot control the 58 actuators on this floor yet.</b> They were imported from PCT14, but Home Assistant’s senders are not in their memories. Sensors and push buttons already work.</span><a href="WizardBus.dc.html" class="btn primary">Teach in all</a></div>',
    'og2': '<div style="display:flex;gap:10px;align-items:center;padding:10px 14px;border-radius:12px;border:1px solid #f3b7b0;background:#fdf2f1;font-size:14px"><span style="flex:1"><b>The FAM14 of this floor is not connected.</b> The 66 bus devices show as unavailable until it is plugged in – the wireless Dachfenster (USB300) still works.</span><a href="XGateways.dc.html" class="btn">Connect gateway</a></div>'}

floors_html = ''
for fl, (fk, fname, gw, mode) in FLOOR.items():
    total = sum(len(ORDER.get(f"{fk}_{g}", [])) for g, _ in GROUPS)
    floors_html += f'''      <section style="display:flex;flex-direction:column;gap:10px">
        <sc-if value="{{{{has_{fk}}}}}" hint-placeholder-val="{{{{true}}}}">
        <div style="display:flex;align-items:baseline;gap:10px;margin-top:6px"><h2 style="margin:0;font-size:18px;font-weight:500">{fname}</h2><span class="muted" style="font-size:13px">{{{{n_{fk}}}}} of {total} devices · bus {fl}</span>
          <button class="btn" onClick="{{{{fold_{fk}}}}}" style="margin-left:auto;min-height:30px;padding:4px 12px;font-size:12.5px">{{{{foldLbl_{fk}}}}}</button></div>
        {BANNER.get(fk, '')}
        <sc-if value="{{{{open_{fk}}}}}" hint-placeholder-val="{{{{true}}}}">
{''.join(group_html(fk, g, label) for g, label in GROUPS)}        </sc-if>
        </sc-if>
      </section>
'''

CHIPS = ''.join(f'<button class="btn" onClick="{{{{k_{k}}}}}" style="min-height:32px;padding:4px 12px;font-size:13px;{{{{ks_{k}}}}}">{lbl} <b style="margin-left:4px">{n}</b></button>'
                for k, lbl, n in [('all', 'All', 201), ('attention', 'Needs attention', 125), ('light', 'Lights', COUNT['light'] + COUNT['dali']), ('cover', 'Shutters', COUNT['cover']),
                                  ('heat', 'Heating', COUNT['heat']), ('sensor', 'Sensors & weather', COUNT['sensor'] + COUNT['weather']), ('button', 'Push buttons', COUNT['button'])])

NEW_BLOCK = f'''      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">{CHIPS}
        <span class="muted" style="font-size:12px;margin-left:auto">No rooms assigned yet – grouped by floor (bus). <a href="Expert.dc.html">Assign rooms</a></span></div>
      <sc-if value="{{{{noHits}}}}" hint-placeholder-val="{{{{false}}}}"><div class="card" style="padding:18px;text-align:center" class="muted">No device matches “{{{{q}}}}”.</div></sc-if>
{floors_html}'''

a = s.index('      <section style="display:flex;flex-direction:column;gap:10px">\n        <h2 style="margin:6px 0 0;font-size:17px;font-weight:500">Erdgeschoss')
b = s.index('      <p class="muted" style="font-size:12px;margin:8px 0 0">The gear opens')
s = s[:a] + NEW_BLOCK + s[b:]

# search box
s = s.replace('<input type="search" placeholder="Device or room" style="font:inherit;font-size:14px;padding:9px 12px;border:1px solid #c9d2de;border-radius:8px;width:220px">',
              '<input type="search" placeholder="Device, floor, address" value="{{q}}" onInput="{{onSearch}}" onChange="{{onSearch}}" style="font:inherit;font-size:14px;padding:9px 12px;border:1px solid #c9d2de;border-radius:8px;width:220px">')
s = s.replace('<div style="font-size:24px;font-weight:500;color:#b25e00">3</div><div class="muted" style="font-size:13px">need your attention ›</div>',
              '<div style="font-size:24px;font-weight:500;color:#b25e00">125</div><div class="muted" style="font-size:13px">need attention · 59 without sender, 66 offline ›</div>')

s = s.replace('<div style="font-size:24px;font-weight:500">197</div><div class="muted" style="font-size:13px">devices set up</div>', '<div style="font-size:24px;font-weight:500">201</div><div class="muted" style="font-size:13px">devices set up</div>')
s = s.replace('<div style="font-size:24px;font-weight:500;color:#b25e00">2/3</div><div class="muted" style="font-size:13px">gateways connected · 2.OG offline</div>', '<div style="font-size:24px;font-weight:500;color:#b25e00">3/4</div><div class="muted" style="font-size:13px">gateways · 3 FAM14 + USB300 · 2.OG offline</div>')
s = s.replace('<li>3 gateways (FAM14 EG, 1.OG, 2.OG – port, base ID)</li>', '<li>4 gateways (FAM14 EG, 1.OG, 2.OG, USB300 – port, base ID)</li>').replace('<li>197 devices with names', '<li>201 devices with names').replace('<b>197 devices and 3 gateways</b>', '<b>201 devices and 4 gateways</b>')
# ---------------------------------------------------------------- script
c0 = s.index('class Component extends DCLogic {')
c1 = s.index('    return {\n      cfg_k:')
ORDER_JS = json.dumps(ORDER, ensure_ascii=False)
DEV_JS = json.dumps(DEV, ensure_ascii=False)
head = '''class Component extends DCLogic {
  constructor(p){ super(p); this.state = { moreOpen: false, cfg: null, ha: null, q: '', kind: 'all', on: { eg_32: true }, pos: { eg_2a: 60 }, tgt: {}, fold: {}, dali: {} }; }
  key(e) { const t = e && e.target; const el = t && t.closest ? t.closest('[data-dev]') : null; return el ? el.getAttribute('data-dev') : null; }
  cmd(e) { const t = e && e.target; const el = t && t.closest ? t.closest('[data-cmd]') : null; return el ? el.getAttribute('data-cmd') : null; }
  dev(k) {
    const d = this.DEV[k]; if (!d) return null;
    const st = this.state, ctl = d.mode === 'ok';
    const base = { name: d.full || d.name, glyph: { heat: '♨', cover: '▤', light: '☀', dali: '☀', weather: '☁', sensor: '◔', button: '⬚' }[d.kind], product: d.product, room: d.room,
      address: d.address, eep: d.eep, seen: d.mode === 'offline' ? 'never (gateway not connected)' : (d.kind === 'dali' ? 'never' : 'a few minutes ago'), src: 'Imported from ' + d.file,
      ent: [{ id: d.ent, state: d.mode === 'offline' ? 'unavailable' : this.stateText(d) }] };
    if (d.kind === 'sensor' || d.kind === 'button') return Object.assign(base, { conn: 'Wireless', sensor: true,
      heard: (d.mode === 'offline' ? 'Not heard yet – the FAM14 of this floor is not connected. ' : 'Heard by the FAM14 of bus ' + d.floor + ' (ESP2 – no signal strength). ') + (d.kind === 'sensor' ? 'Taught into FHK14 ' + d.targets.join(', ') + ' as room temperature.' : 'Switches directly: ' + d.targets.join(', ') + '.') });
    if (d.kind === 'weather') return Object.assign(base, { conn: 'Bus ' + d.floor + ' · FWG14MS', sensor: true, heard: 'Weather station gateway on the bus – reports dawn, temperature, wind and rain.' });
    if (d.wireless) return Object.assign(base, { conn: 'Wireless · USB300 · ' + d.dbm + ' dBm', gateway: 'USB300 (Id: 2)', sender: d.sender, teach: d.mode === 'ok', cover: d.kind === 'cover', src: 'Taught in through the USB300 (Wizard B)' });
    return Object.assign(base, { conn: 'Bus ' + d.floor + ' · address ' + d.product.split('address ')[1], gateway: 'FAM14 ' + d.floor + ' (Id: ' + d.gw + ')', sender: d.sender, teach: ctl, cover: d.kind === 'cover' });
  }
  stateText(d) {
    const st = this.state;
    if (d.kind === 'light' || d.kind === 'dali') return st.on[d.id] ? 'on' : 'off';
    if (d.kind === 'cover') { const p = st.pos[d.id] ?? 100; return p === 100 ? 'open' : (p === 0 ? 'closed' : p + ' % open'); }
    if (d.kind === 'heat') return d.temp + ' °C';
    if (d.kind === 'sensor' || d.kind === 'weather') return d.temp + ' °C';
    return 'off';
  }
  card(d) {
    const st = this.state, off = d.mode === 'offline', noSend = d.mode === 'sender';
    const grey = 'height:fit-content;background:#eef1f5;color:#384656', amber = 'height:fit-content;background:#fff3e0;color:#9a4a00', yellow = 'height:fit-content;background:#fff3d6;color:#8a5a00', green = 'height:fit-content;background:#e3f3e7;color:#1f6b33';
    const actuator = ['light', 'dali', 'cover', 'heat'].includes(d.kind);
    let chip = this.stateText(d), chipStyle = grey, line = '', btn = '';
    if (d.kind === 'light' || d.kind === 'dali') { chip = st.on[d.id] ? 'On' : 'Off'; chipStyle = st.on[d.id] ? yellow : grey; btn = st.on[d.id] ? 'Turn off' : 'Turn on'; line = d.kind === 'dali' ? 'Never reported – group may be unused' : 'Last reported 4 min ago'; }
    if (d.kind === 'cover') { const p = st.pos[d.id] ?? 100; chip = p === 100 ? 'Open' : (p === 0 ? 'Closed' : p + ' %'); line = 'Travel time not measured – 25 s used'; }
    if (d.kind === 'heat') { chip = d.temp + ' °C'; line = d.sensor ? 'Room temperature from sensor ' + d.sensor : 'No room sensor taught in'; }
    if (d.kind === 'sensor') { chip = d.temp + ' °C'; chipStyle = green; line = d.hum + ' % · feeds FHK14 ' + d.targets.join(', '); }
    if (d.kind === 'weather') { chip = d.temp + ' °C'; chipStyle = green; line = '118 lx · wind 0.8 m/s · no rain'; }
    if (d.kind === 'button') { chip = '–'; line = 'Switches directly: ' + d.targets.join(', '); }
    if (d.wireless) line = (d.mode === 'ok' ? 'Wireless · USB300 ' : 'Weak signal ') + d.dbm + ' dBm' + (d.kind === 'cover' ? ' · travel time not measured' : '');
    if (off) { chip = 'Unavailable'; chipStyle = grey; line = 'FAM14 2.OG not connected'; }
    else if (noSend && actuator) { chip = 'Not controllable'; chipStyle = amber; line = 'HA sender ' + d.sender + ' not taught in'; }
    const tgt = st.tgt[d.id] ?? d.target;
    return { id: d.id, name: d.name, full: d.full || d.name, product: d.product, chip, chipStyle, line, btn,
      target: (tgt ?? 21).toFixed(1) + ' °C', isLight: d.kind === 'light' || d.kind === 'dali', isCover: d.kind === 'cover', isHeat: d.kind === 'heat',
      ctlStyle: (off || noSend) ? 'opacity:.45;pointer-events:none' : '', border: off ? 'opacity:.7' : (noSend && actuator ? 'border-color:#f0b35a' : ''), lineStyle: (noSend && actuator) ? 'color:#9a4a00' : '' };
  }
  match(d) {
    const st = this.state, q = st.q.trim().toLowerCase(), k = st.kind;
    if (k === 'attention' && !(d.mode === 'offline' || (d.mode === 'sender' && ['light', 'dali', 'cover', 'heat'].includes(d.kind)))) return false;
    if (k === 'light' && !(d.kind === 'light' || d.kind === 'dali')) return false;
    if (k === 'sensor' && !(d.kind === 'sensor' || d.kind === 'weather')) return false;
    if (['cover', 'heat', 'button'].includes(k) && d.kind !== k) return false;
    if (!q) return true;
    return [d.name, d.full || '', d.product, d.address, d.room, d.floor].join(' ').toLowerCase().includes(q);
  }
  renderVals() {
    this.DEV = this.DEV || ''' + DEV_JS + ''';
    const ORDER = ''' + ORDER_JS + ''';
    const fresh = (this.props.stage ?? 'done') === 'fresh';
    const st = this.state, v = {}, active = (st.q.trim() !== '' || st.kind !== 'all');
    let hits = 0;
    ['eg', 'og1', 'og2'].forEach(fk => {
      let nf = 0;
      ['heat', 'cover', 'light', 'dali', 'weather', 'sensor', 'button'].forEach(g => {
        const key = fk + '_' + g, ids = ORDER[key] || [];
        const list = ids.map(id => this.DEV[id]).filter(d => this.match(d));
        nf += list.length;
        v['L_' + key] = list.map(d => this.card(d)); v['n_' + key] = String(list.length); v['has_' + key] = list.length > 0;
        if (g === 'dali') { const o = !!st.dali[key] || (active && st.q.trim() !== ''); v['show_' + key] = o; v['lbl_' + key] = o ? 'Hide' : 'Show ' + list.length; v['tg_' + key] = () => this.setState({ dali: Object.assign({}, st.dali, { [key]: !st.dali[key] }) }); }
        else v['show_' + key] = true;
      });
      hits += nf; v['n_' + fk] = String(nf); v['has_' + fk] = nf > 0;
      v['open_' + fk] = !st.fold[fk]; v['foldLbl_' + fk] = st.fold[fk] ? 'Show' : 'Collapse';
      v['fold_' + fk] = () => this.setState({ fold: Object.assign({}, st.fold, { [fk]: !st.fold[fk] }) });
    });
    ['all', 'attention', 'light', 'cover', 'heat', 'sensor', 'button'].forEach(k => { v['k_' + k] = () => this.setState({ kind: k }); v['ks_' + k] = st.kind === k ? 'background:#1d5aa6;color:#fff;border-color:#1d5aa6' : ''; });
    v.noHits = hits === 0; v.q = st.q;
    v.onSearch = (e) => this.setState({ q: String((e && e.target && e.target.value) || '') });
    v.toggle = (e) => { const k = this.key(e); if (k) this.setState({ on: Object.assign({}, st.on, { [k]: !st.on[k] }) }); };
    v.cover = (e) => { const k = this.key(e), c = this.cmd(e); if (k) this.setState({ pos: Object.assign({}, st.pos, { [k]: c === 'up' ? 100 : (c === 'down' ? 0 : 50) }) }); };
    v.heat = (e) => { const k = this.key(e), c = this.cmd(e); if (!k) return; const cur = st.tgt[k] ?? this.DEV[k].target ?? 21; this.setState({ tgt: Object.assign({}, st.tgt, { [k]: Math.max(8, Math.min(30, cur + (c === '+' ? 0.5 : -0.5))) }) }); };
    v.openCfg = (e) => { const k = this.key(e); if (k) this.setState({ cfg: k, ha: null }); };
    v.openHa = (e) => { const k = this.key(e); if (k) this.setState({ ha: (this.DEV[k].full || this.DEV[k].name) }); };
    const d = this.state.cfg ? this.dev(this.state.cfg) : null;
    const act = d && !d.sensor, c = this.state.cover ?? 60;
    return Object.assign(v, {
'''
s = s[:c0] + head + s[c1 + len('    return {\n'):]
# drop the per-card handlers of the old five cards
s = s.replace("      cfg_k: open('k'), cfg_s: open('s'), cfg_f: open('f'), cfg_h: open('h'), cfg_d: open('d'),\n      ha_k: ha('k'), ha_s: ha('s'), ha_f: ha('f'), ha_h: ha('h'), ha_d: ha('d'),\n", '')
# close Object.assign
i = s.index("      coverUp: () => this.setState({ cover: 100 }), coverDown: () => this.setState({ cover: 0 }), coverStop: () => this.setState({ cover: 60 })\n    };")
s = s.replace("      coverUp: () => this.setState({ cover: 100 }), coverDown: () => this.setState({ cover: 0 }), coverStop: () => this.setState({ cover: 60 })\n    };",
              "      coverUp: () => this.setState({ cover: 100 }), coverDown: () => this.setState({ cover: 0 }), coverStop: () => this.setState({ cover: 60 })\n    });")
s = s.replace("cfgTeachHref: act && d.conn.startsWith('Bus') ? 'WizardBus.dc.html' : 'WizardActuator.dc.html',", "cfgTeachHref: 'WizardBus.dc.html',")
s = s.replace('<option>{{cfgGateway}}</option><option>FAM14 EG (Id: 0)</option><option>FAM14 1.OG (Id: 1)</option>', '<option>{{cfgGateway}}</option><option>FAM14 EG (Id: 0)</option><option>FAM14 1.OG (Id: 1)</option><option>FAM14 2.OG (Id: 4)</option><option>USB300 (Id: 2)</option>')
open(F, 'w').write(s)
print('ok', len(s), COUNT)
