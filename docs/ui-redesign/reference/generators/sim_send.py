# Send form with live preview (values only when in range) + improved simulation page.
# Exec'd from pages.py after diag_pages.py.

def _entry(file):
    for f, params in PAGES:
        if f == file:
            return params

S_SEL = 'font:inherit;font-size:13px;padding:7px 8px;border:1px solid #c9d2de;border-radius:8px;background:#fff'
S_INP = 'font:inherit;font-size:13px;padding:7px 9px;border:1px solid #c9d2de;border-radius:8px'
LBL = 'display:flex;flex-direction:column;gap:4px;font-size:12px;color:#5b6878'

# JS helpers shared by both pages: ESP2 checksum, ESP3 CRC8, hex formatting, range check.
HELPERS = '''
  hx(b) { return b.map(x => x.toString(16).toUpperCase().padStart(2, '0')).join(' '); }
  esp2(h, org, data, sender, status) { const b = [h, org].concat(data, sender, [status]); return 'A5 5A ' + this.hx(b.concat([b.reduce((a, x) => a + x, 0) & 255])); }
  crc8(b) { let c = 0; b.forEach(x => { c ^= x; for (let i = 0; i < 8; i++) c = (c & 128) ? ((c << 1) ^ 7) & 255 : (c << 1) & 255; }); return c; }
  esp3(rorg, data, sender, status, dbm) { const h = [0, 4 + data.length + 2, 7, 1], d = [rorg].concat(data, sender, [status]), o = [3, 255, 255, 255, 255, dbm, 0];
    return this.hx([0x55].concat(h, [this.crc8(h)], d, o, [this.crc8(d.concat(o))])); }
  num(e, fallback) { const v = parseFloat(String((e && e.target && e.target.value) || '').replace(',', '.')); return isNaN(v) ? fallback : v; }
  str(e) { return String((e && e.target && e.target.value) || ''); }
'''

# ------------------------------------------------------------------ send form (live telegrams)
SEND_BLOCK = f'''    <sc-if value="{{{{send}}}}" hint-placeholder-val="{{{{false}}}}">
      <section class="card" style="padding:14px 16px;display:flex;flex-direction:column;gap:12px;border-color:#9fb4cf">
        <h2 class="h3">Send EnOcean telegram</h2>
        <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">
          <label style="{LBL}">Gateway *<select style="{S_SEL}"><option>EnOcean Gateway - fam14 (Id: 0) (base id FF-AA-80-00)</option><option>USB300 - enocean-usb300 (Id: 1) (base id FF-80-12-00)</option><option>FGW14-USB - fgw14usb (Id: 2) (base id FF-AA-80-00)</option></select></label>
          <label style="{LBL}">Input *<select style="{S_SEL}" onChange="{{{{setMode}}}}"><option value="eep">EEP fields</option><option value="teach_in">profile teach-in (sensor announces itself)</option><option value="eltako_teach_in">ELTAKO teach-in (actuator learns the sender)</option><option value="raw">raw ESP2 hex</option></select></label>
          <sc-if value="{{{{isFields}}}}" hint-placeholder-val="{{{{true}}}}">
            <label style="{LBL}">EEP *<select style="{S_SEL}" onChange="{{{{setEep}}}}"><option value="dim">A5-38-08 - Central command: dimming</option><option value="sw">A5-38-08 - Central command: switching</option><option value="cov">H5-3F-7F - Eltako cover</option><option value="tmp">A5-02-05 - Temperature sensor 0 … 40 °C</option></select><span style="font-size:11.5px">{{{{eepHelp}}}}</span></label>
            <label style="{LBL}">Sender id *<input class="mono" value="00-00-B0-07" style="{S_INP}"><span style="font-size:11.5px">Local id for bus gateways, base id + offset for transceivers.</span></label>
          </sc-if>
        </div>
        <sc-if value="{{{{isFields}}}}" hint-placeholder-val="{{{{true}}}}">
          <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">
            <sc-if value="{{{{eDim}}}}" hint-placeholder-val="{{{{true}}}}">
              <label style="{LBL}">dimming value (0 … 100 %)<input type="number" value="{{{{dim}}}}" onChange="{{{{setDim}}}}" style="{S_INP};{{{{dimBorder}}}}"><span style="font-size:11.5px">{{{{dimHint}}}}</span></label>
              <label style="{LBL}">ramping time (0 … 255 s)<input type="number" value="{{{{ramp}}}}" onChange="{{{{setRamp}}}}" style="{S_INP};{{{{rampBorder}}}}"><span style="font-size:11.5px">0 = dimmer’s own speed</span></label>
              <label style="{LBL}">switching command<select style="{S_SEL}" onChange="{{{{setOn}}}}"><option value="1">on</option><option value="0">off</option></select></label>
            </sc-if>
            <sc-if value="{{{{eSw}}}}" hint-placeholder-val="{{{{false}}}}">
              <label style="{LBL}">switching command<select style="{S_SEL}" onChange="{{{{setOn}}}}"><option value="1">on</option><option value="0">off</option></select></label>
              <label style="{LBL}">time (0 … 6553.5 s)<input type="number" value="{{{{swTime}}}}" onChange="{{{{setSwTime}}}}" style="{S_INP};{{{{swBorder}}}}"><span style="font-size:11.5px">0 = no timer</span></label>
            </sc-if>
            <sc-if value="{{{{eCov}}}}" hint-placeholder-val="{{{{false}}}}">
              <label style="{LBL}">command<select style="{S_SEL}" onChange="{{{{setCmd}}}}"><option value="1">up</option><option value="2">down</option><option value="0">stop</option></select></label>
              <label style="{LBL}">time (1 … 255 s)<input type="number" value="{{{{covTime}}}}" onChange="{{{{setCovTime}}}}" style="{S_INP};{{{{covBorder}}}}"><span style="font-size:11.5px">how long the motor runs</span></label>
            </sc-if>
            <sc-if value="{{{{eTmp}}}}" hint-placeholder-val="{{{{false}}}}">
              <label style="{LBL}">temperature (0 … 40 °C)<input type="number" step="0.1" value="{{{{tmp}}}}" onChange="{{{{setTmp}}}}" style="{S_INP};{{{{tmpBorder}}}}"><span style="font-size:11.5px">encoded in 255 steps of 0.16 K</span></label>
            </sc-if>
          </div>
        </sc-if>
        <sc-if value="{{{{isRaw}}}}" hint-placeholder-val="{{{{false}}}}">
          <label style="{LBL}">ESP2 telegram (hex) *<input class="mono" value="{{{{raw}}}}" onChange="{{{{setRaw}}}}" placeholder="0b 07 00 00 00 09 00 00 b0 05 30  (11 body bytes, or 14 with A5 5A + checksum)" style="{S_INP}"><span style="font-size:11.5px">11 body bytes, or the full frame A5 5A … checksum (checksum is validated). Decoded as {{{{rawAs}}}}.</span></label>
        </sc-if>
        <sc-if value="{{{{isTeach}}}}" hint-placeholder-val="{{{{false}}}}">
          <div class="muted" style="font-size:12.5px">A teach-in telegram carries no values – it only announces a profile or asks an actuator to learn the sender. Its frame is shown below; there is nothing to decode.</div>
        </sc-if>
        <div style="border:1px solid #dce2ea;border-radius:10px;overflow:hidden">
          <div style="display:flex;gap:10px;align-items:center;padding:8px 12px;background:#f6f8fb;font-size:12px"><b style="font-size:13px">This telegram</b><span class="muted">updates while you type</span><span style="margin-left:auto" class="chip {{{{checkClass}}}}">{{{{checkLabel}}}}</span></div>
          <div class="mono" style="background:#0f1a2a;color:#d6e4f5;padding:8px 12px">{{{{frame}}}}</div>
          <sc-if value="{{{{showValues}}}}" hint-placeholder-val="{{{{true}}}}">
            <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:8px 12px;font-size:13px"><span class="muted" style="font-size:12px">Values</span><sc-for list="{{{{values}}}}" as="v" hint-placeholder-count="3"><span class="chip grey" style="font-size:12px"><b>{{{{v.k}}}}</b> {{{{v.v}}}}</span></sc-for></div>
          </sc-if>
          <sc-if value="{{{{showRange}}}}" hint-placeholder-val="{{{{false}}}}">
            <div style="padding:8px 12px;font-size:13px;color:#b42318;background:#fde8e6">{{{{rangeMsg}}}} – values are only shown for a telegram inside the value range.</div>
          </sc-if>
        </div>
        <div style="display:flex;gap:10px;align-items:center"><button class="btn primary" style="{{{{sendStyle}}}}">Send</button><button class="btn" onClick="{{{{toggleSend}}}}">Close</button><span class="muted" style="font-size:12px">{{{{sendNote}}}}</span></div>
      </section>
    </sc-if>'''

SEND_JS = '''
  sendVals() {
    const s = this.state, f = s.f;
    const sender = [0, 0, 0xB0, 7], vals = [], bad = [];
    let frame = '', rawAs = 'A5-38-08 (dimming when DB3 = 02, else switching)', check = 'ok';
    const ir = (v, lo, hi) => v >= lo && v <= hi;
    if (s.mode === 'raw') {
      const b = s.raw.replace(/[^0-9a-fA-F]/g, '').match(/.{2}/g) || [];
      let body = b.map(x => parseInt(x, 16));
      if (body.length === 14 && body[0] === 0xA5 && body[1] === 0x5A) { const sum = body.slice(2, 13).reduce((a, x) => a + x, 0) & 255; if (sum !== body[13]) check = 'checksum wrong'; body = body.slice(2, 13); }
      if (body.length !== 11) { check = 'needs 11 or 14 bytes'; frame = s.raw || '–'; }
      else {
        frame = this.esp2(body[0], body[1], body.slice(2, 6), body.slice(6, 10), body[10]);
        const d = body.slice(2, 6);
        if (body[1] !== 7) bad.push('ORG ' + body[1].toString(16).padStart(2, '0') + ' is no 4BS telegram');
        else if (!(d[3] & 8)) vals.push({ k: 'teach-in', v: 'LRN bit set – no values' });
        else if (d[0] === 2) { if (!ir(d[1], 0, 100)) bad.push('dimming value ' + d[1] + ' is outside 0 … 100 %'); vals.push({ k: 'command', v: '2 dimming' }, { k: 'dimming value', v: d[1] + ' %' }, { k: 'ramping time', v: d[2] + ' s' }, { k: 'on', v: (d[3] & 1) ? 'yes' : 'no' }); }
        else if (d[0] === 1) vals.push({ k: 'command', v: '1 switching' }, { k: 'time', v: ((d[1] << 8 | d[2]) / 10) + ' s' }, { k: 'on', v: (d[3] & 1) ? 'yes' : 'no' });
        else bad.push('command ' + d[0] + ' is not defined for A5-38-08');
      }
    } else if (s.mode === 'teach_in' || s.mode === 'eltako_teach_in') {
      const pl = { dim: [0xE0, 0x40, 0x0D, 0x80], sw: [0xE0, 0x40, 0x0D, 0x80], cov: [0xFF, 0xF8, 0x0D, 0x80], tmp: [0x08, 0x28, 0x0D, 0x80] }[s.eep];
      frame = this.esp2(0x6B, 7, pl, sender, 0x80);
    } else if (s.eep === 'dim') {
      if (!ir(f.dim, 0, 100)) bad.push('dimming value ' + f.dim + ' is outside 0 … 100 %');
      if (!ir(f.ramp, 0, 255)) bad.push('ramping time ' + f.ramp + ' is outside 0 … 255 s');
      frame = this.esp2(0x6B, 7, [2, Math.max(0, Math.min(255, Math.round(f.dim))), Math.max(0, Math.min(255, Math.round(f.ramp))), 8 | f.on], sender, 0);
      vals.push({ k: 'command', v: '2 dimming' }, { k: 'dimming value', v: f.dim + ' %' }, { k: 'ramping time', v: f.ramp + ' s' }, { k: 'on', v: f.on ? 'yes' : 'no' });
    } else if (s.eep === 'sw') {
      if (!ir(f.swTime, 0, 6553.5)) bad.push('time ' + f.swTime + ' is outside 0 … 6553.5 s');
      const t = Math.max(0, Math.min(65535, Math.round(f.swTime * 10)));
      frame = this.esp2(0x6B, 7, [1, t >> 8, t & 255, 8 | f.on], sender, 0);
      vals.push({ k: 'command', v: '1 switching' }, { k: 'time', v: f.swTime + ' s' }, { k: 'on', v: f.on ? 'yes' : 'no' });
    } else if (s.eep === 'cov') {
      if (!ir(f.covTime, 1, 255)) bad.push('time ' + f.covTime + ' is outside 1 … 255 s');
      frame = this.esp2(0x6B, 7, [0, Math.max(0, Math.min(255, Math.round(f.covTime))), f.cmd, 8], sender, 0);
      vals.push({ k: 'command', v: ['stop', 'up', 'down'][f.cmd] }, { k: 'time', v: f.covTime + ' s' });
    } else {
      if (!ir(f.tmp, 0, 40)) bad.push('temperature ' + f.tmp + ' °C is outside 0 … 40 °C');
      const db1 = Math.max(0, Math.min(255, Math.round((40 - f.tmp) * 255 / 40)));
      frame = this.esp2(0x6B, 7, [0, 0, db1, 8], sender, 0);
      vals.push({ k: 'temperature', v: (40 - db1 * 40 / 255).toFixed(1) + ' °C' }, { k: 'raw DB1', v: '0x' + db1.toString(16).toUpperCase().padStart(2, '0') });
    }
    const ok = !bad.length && check === 'ok';
    const red = 'border-color:#b42318;background:#fff7f6';
    return {
      isFields: s.mode === 'eep' || s.mode === 'teach_in' || s.mode === 'eltako_teach_in', isRaw: s.mode === 'raw', isTeach: s.mode === 'teach_in' || s.mode === 'eltako_teach_in',
      eDim: s.mode === 'eep' && s.eep === 'dim', eSw: s.mode === 'eep' && s.eep === 'sw', eCov: s.mode === 'eep' && s.eep === 'cov', eTmp: s.mode === 'eep' && s.eep === 'tmp',
      eepHelp: { dim: 'Dimmer command (FUD14, FUD61, FD2G14 …)', sw: 'Switching command (FSR14, FSR61 …)', cov: 'Shutter command (FSB14, FSB61)', tmp: 'Temperature telegram of a sensor' }[s.eep],
      dim: String(f.dim), ramp: String(f.ramp), swTime: String(f.swTime), covTime: String(f.covTime), tmp: String(f.tmp), raw: s.raw, rawAs,
      dimBorder: ir(f.dim, 0, 100) ? '' : red, rampBorder: ir(f.ramp, 0, 255) ? '' : red, swBorder: ir(f.swTime, 0, 6553.5) ? '' : red, covBorder: ir(f.covTime, 1, 255) ? '' : red, tmpBorder: ir(f.tmp, 0, 40) ? '' : red,
      dimHint: ir(f.dim, 0, 100) ? 'brightness the dimmer goes to' : 'outside the value range',
      frame, values: vals, showValues: ok && !(s.mode === 'teach_in' || s.mode === 'eltako_teach_in'), showRange: !!bad.length, rangeMsg: bad.join(' · '),
      checkLabel: check !== 'ok' ? check : (bad.length ? 'out of range' : 'valid'), checkClass: check !== 'ok' || bad.length ? 'bad' : 'ok',
      sendStyle: ok ? '' : 'opacity:.4;pointer-events:none', sendNote: ok ? 'Sent through the selected gateway. The result appears in the list below.' : 'Nothing is sent while a value is outside its range.',
      setMode: (e) => this.setState({ mode: this.str(e) || 'eep' }), setEep: (e) => this.setState({ eep: this.str(e) || 'dim' }),
      setDim: (e) => this.setState({ f: Object.assign({}, f, { dim: this.num(e, f.dim) }) }), setRamp: (e) => this.setState({ f: Object.assign({}, f, { ramp: this.num(e, f.ramp) }) }),
      setOn: (e) => this.setState({ f: Object.assign({}, f, { on: this.str(e) === '0' ? 0 : 1 }) }), setSwTime: (e) => this.setState({ f: Object.assign({}, f, { swTime: this.num(e, f.swTime) }) }),
      setCmd: (e) => this.setState({ f: Object.assign({}, f, { cmd: parseInt(this.str(e) || '1', 10) }) }), setCovTime: (e) => this.setState({ f: Object.assign({}, f, { covTime: this.num(e, f.covTime) }) }),
      setTmp: (e) => this.setState({ f: Object.assign({}, f, { tmp: this.num(e, f.tmp) }) }), setRaw: (e) => this.setState({ raw: this.str(e) })
    };
  }'''

tp = _entry('XTelegrams.dc.html')
b = tp['body']
i0 = b.index('    <sc-if value="{{send}}"')
i1 = b.index('</sc-if>', i0) + len('</sc-if>')
tp['body'] = b[:i0] + SEND_BLOCK + b[i1:]
sc = tp['script']
sc = sc.replace("this.state = { paused: false, send: false, detail: false, identify: false, synced: false };",
                "this.state = { paused: false, send: true, detail: false, identify: false, synced: false, mode: 'eep', eep: 'dim', raw: 'A5 5A 6B 07 02 3C 00 09 00 00 B0 07 00 70', f: { dim: 60, ramp: 0, on: 1, swTime: 0, cmd: 1, covTime: 30, tmp: 21.5 } };")
sc = sc.replace("    return { pauseLabel:", "    return Object.assign(this.sendVals(), { pauseLabel:")
sc = sc.replace("synced: s.synced, syncGrafana: () => this.setState({ synced: !s.synced }) };", "synced: s.synced, syncGrafana: () => this.setState({ synced: !s.synced }) });")
tp['script'] = sc + HELPERS + SEND_JS
tp['h'] = 1300

# ------------------------------------------------------------------ simulation
for i, (f, _) in enumerate(PAGES):
    if f == 'XSimulation.dc.html':
        del PAGES[i]
        break

def gw_btn(k, name, typ, base, devs, conf, link):
    return (f'<button onClick="{{{{pick_{k}}}}}" style="{{{{gs_{k}}}}};font:inherit;text-align:left;cursor:pointer;border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:3px;width:100%">'
            f'<span style="display:flex;gap:6px;align-items:center"><b style="font-size:13.5px">{name}</b><span class="chip info" style="margin-left:auto">simulated</span></span>'
            f'<span class="muted" style="font-size:12px">{typ} · {link}</span><span class="mono muted" style="font-size:11.5px">{base}</span>'
            f'<span style="font-size:12px">{devs} devices · <span style="color:{"#9a4a00" if conf == "0" else "#1f6b33"}">{conf} configured</span></span></button>')

HINT_ = lambda t: f'<span class="muted" style="display:block;font-size:11.5px">{t}</span>'

SIM_BODY = f'''    <section class="card" style="padding:12px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;{{{{bannerStyle}}}}">
      <span class="chip {{{{activeChip}}}}">{{{{activeLabel}}}}</span>
      <span style="font-size:13px;flex:1">3 simulated gateways · 24 devices · <b>{{{{confCount}}}} configured</b> · {{{{repCount}}}} sending on their own. The telegrams are sent by the backend – this page does not have to stay open.</span>
      <button class="btn" onClick="{{{{toggleActive}}}}">{{{{activeAction}}}}</button>
    </section>
    <sc-if value="{{{{notTaken}}}}" hint-placeholder-val="{{{{true}}}}">
      <section class="card" style="padding:12px 16px;display:flex;gap:12px;align-items:center;border-color:#f0b35a;background:#fff8ec">
        <span style="font-size:20px">!</span>
        <div style="flex:1;font-size:13px"><b>24 simulated devices send telegrams, but none of them is configured.</b> Home Assistant sees them as unknown addresses (Statistics: 24 unknown) and creates no entities.</div>
        <button class="btn primary" onClick="{{{{takeAll}}}}">Take all 24 over into the configuration</button>
      </section>
    </sc-if>
    <div style="display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap">
      <aside style="flex:0 1 270px;display:flex;flex-direction:column;gap:8px">
        <div class="muted" style="font-size:12px;font-weight:500;letter-spacing:.04em">SIMULATED GATEWAYS</div>
        {gw_btn('lan', 'Simulated LAN gateway', 'mgw-lan · ESP3', 'FF-C0-01-00 · Id 1', '8', '{{lanConf}}', 'radio')}
        {gw_btn('usb', 'Simulated USB300', 'enocean-usb300 · ESP3', 'FF-C0-02-00 · Id 2', '8', '{{usbConf}}', 'radio')}
        {gw_btn('fam', 'Simulated FAM14', 'fam14 · ESP2', 'FF-C0-03-00 · Id 3', '8', '{{famConf}}', 'bus')}
        <button class="btn" style="justify-content:center">+ Add simulated gateway</button>
        <div class="card" style="padding:10px 12px;font-size:12.5px;display:flex;flex-direction:column;gap:6px;background:#f6f8fb">
          <b>Virtual device on a real gateway</b>
          <span class="muted">Its telegrams are really transmitted – a simulated wall switch can switch a real actuator.</span>
          <span>EnOcean Gateway - fam14 (Id: 0) <button class="btn" style="min-height:26px;padding:2px 8px;font-size:12px">+ Add device</button></span>
          <span>FAM14 FF-D0-30-00 (Id: 4) <span class="muted">not connected</span></span>
        </div>
        <div class="card" style="padding:10px 12px;font-size:12.5px;display:flex;flex-direction:column;gap:6px">
          <b>Shared air</b>
          <label style="display:flex;gap:6px;align-items:center"><input type="checkbox" checked onChange="{{{{toggleShared}}}}"> radio devices are heard by every simulated radio gateway</label>
          <span class="muted">{{{{sharedNote}}}}</span>
        </div>
      </aside>

      <section style="flex:999 1 640px;min-width:0;display:flex;flex-direction:column;gap:12px">
        <div class="card" style="padding:12px 16px;display:flex;flex-direction:column;gap:10px">
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 class="h3" style="font-size:16px">{{{{gName}}}}</h2><span class="chip info">simulated</span><span class="chip grey">{{{{gType}}}}</span><span class="chip ok">ready</span>
            <span style="margin-left:auto;display:flex;gap:6px;flex-wrap:wrap"><button class="btn" title="Sends the base id info telegram – the answer a real gateway gives when it is asked for its base id">Send base id</button><button class="btn">+ Add device</button><button class="btn" title="Adds light, dimmer, cover, heating, sensors">+ Examples</button><button class="btn" style="color:#b42318">Remove gateway</button></span></div>
          <div class="muted" style="font-size:12px;display:flex;gap:14px;flex-wrap:wrap"><span>Gateway id <b>{{{{gId}}}}</b></span><span>Base id <span class="mono">{{{{gBase}}}}</span></span><span>Addresses {{{{gAddr}}}}</span><span>Connection <span class="mono">{{{{gPath}}}}</span></span><span>Telegrams are injected into this gateway</span></div>
          <sc-if value="{{{{isRadio}}}}" hint-placeholder-val="{{{{true}}}}">
            <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;padding:10px 12px;border-radius:10px;background:#f4f8fd">
              <label style="{LBL}">Signal it reports<input type="number" value="{{{{dbm}}}}" onChange="{{{{setDbm}}}}" style="{S_INP}"><span style="font-size:11.5px">dBm, written into every ESP3 frame</span></label>
              <label style="{LBL}">Spread (±)<input type="number" value="5" style="{S_INP}"><span style="font-size:11.5px">random per telegram</span></label>
              <label style="{LBL}">Through a repeater<select style="{S_SEL}"><option>never</option><option>10 % (1 hop)</option><option>50 % (1 hop)</option><option>always (2 hops)</option></select></label>
              <label style="{LBL}">Lost telegrams<select style="{S_SEL}"><option>0 %</option><option>5 %</option><option>20 %</option></select><span style="font-size:11.5px">tests Radio reception</span></label>
            </div>
          </sc-if>
          <sc-if value="{{{{isBus}}}}" hint-placeholder-val="{{{{false}}}}">
            <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:10px 12px;border-radius:10px;background:#f4f8fd;font-size:13px">
              <label style="display:flex;gap:6px;align-items:center"><input type="checkbox" checked> answers the bus scan with a model per position</label>
              <label style="display:flex;gap:6px;align-items:center"><input type="checkbox" checked> keeps a virtual actuator memory (read / write / teach-in)</label>
              <span class="muted" style="font-size:12px">Today the 8 positions answer without a model – Buses &amp; radio and the bus scan cannot tell what they are.</span>
            </div>
          </sc-if>
        </div>

        <section class="card" style="overflow-x:auto">
          <table style="width:100%;border-collapse:collapse">
            <thead><tr><th>Address</th><th>Name</th><th>Kind · EEP</th><th>In Home Assistant</th><th>Sends on its own</th><th>Last sent</th><th></th></tr></thead>
            <tbody>
              <tr onClick="{{{{exLight}}}}" style="cursor:pointer"><td class="mono">{{{{a1}}}}</td><td><b>Light</b>{HINT_('controlled by HA')}</td><td>light · <span class="mono">M5-38-08</span>{HINT_('sender {{s1}} · A5-38-08')}</td><td><span style="{{{{haStyle}}}}">{{{{inHa1}}}}</span></td><td class="muted">only when triggered</td><td class="muted">–</td><td style="white-space:nowrap"><button class="btn" style="min-height:28px;padding:3px 10px">Send</button> <span class="muted">▾</span></td></tr>
              <sc-if value="{{{{openLight}}}}" hint-placeholder-val="{{{{false}}}}"><tr><td colspan="7" style="background:#f9fafc">
                <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start">
                  <div style="flex:1 1 300px;display:flex;flex-direction:column;gap:8px">
                    <div class="muted" style="font-size:12px;font-weight:500">WHAT HOME ASSISTANT SENT – AND THE ANSWER</div>
                    <div style="font-size:13px">22:41:02 · HA → <b>switch on</b> (sender {{{{s1}}}}) · the simulated actuator answered with <span class="mono">state on</span> after 0.05 s</div>
                    <div style="font-size:13px">Taught-in senders: <span class="chip grey mono">{{{{s1}}}} A5-38-08 · Home Assistant</span> <button class="btn" style="min-height:26px;padding:2px 8px;font-size:12px">+ teach in</button></div>
                  </div>
                  <div style="display:flex;gap:6px;flex-wrap:wrap"><button class="btn">Profile teach-in (RPS)</button><button class="btn">ELTAKO teach-in</button><button class="btn" style="color:#b42318">Delete</button></div>
                </div></td></tr></sc-if>
              <tr onClick="{{{{exTemp}}}}" style="cursor:pointer;background:{{{{tempRowBg}}}}"><td class="mono">{{{{a5}}}}</td><td><b>Temperature and humidity sensor</b></td><td>sensor · <span class="mono">A5-04-02</span></td><td><span style="{{{{haStyle}}}}">{{{{inHa5}}}}</span></td><td>{{{{repLabel}}}}</td><td class="mono">{{{{lastSent}}}}</td><td style="white-space:nowrap"><button class="btn primary" style="min-height:28px;padding:3px 10px" onClick="{{{{sendTemp}}}}">Send</button> <span class="muted">▾</span></td></tr>
              <sc-if value="{{{{openTemp}}}}" hint-placeholder-val="{{{{true}}}}"><tr><td colspan="7" style="background:#f9fafc">
                <div style="display:flex;flex-direction:column;gap:10px">
                  <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">
                    <label style="{LBL}">Temperature (−20 … 60 °C)<input type="number" step="0.1" value="{{{{tT}}}}" onChange="{{{{setT}}}}" style="{S_INP};{{{{tBorder}}}}"><span style="font-size:11.5px">250 steps of 0.32 K</span></label>
                    <label style="{LBL}">Humidity (0 … 100 %)<input type="number" value="{{{{tH}}}}" onChange="{{{{setH}}}}" style="{S_INP};{{{{hBorder}}}}"><span style="font-size:11.5px">250 steps of 0.4 %</span></label>
                    <label style="{LBL}">Send on its own every<select style="{S_SEL}" onChange="{{{{setInt}}}}"><option value="0">only when triggered</option><option value="5">5 s</option><option value="15">15 s</option><option value="60">60 s</option><option value="300">300 s</option><option value="900">900 s</option></select><span style="font-size:11.5px">like a real sensor</span></label>
                    <label style="{LBL}">Typical values<select style="{S_SEL}" onChange="{{{{preset}}}}"><option value="">choose …</option><option value="room">living room 21.5 °C / 45 %</option><option value="bath">bathroom after a shower 24 °C / 85 %</option><option value="frost">unheated 4 °C / 70 %</option></select></label>
                  </div>
                  <div style="border:1px solid #dce2ea;border-radius:10px;overflow:hidden;background:#fff">
                    <div style="display:flex;gap:10px;align-items:center;padding:8px 12px;background:#f6f8fb;font-size:12px"><b style="font-size:13px">Telegram this device sends</b><span class="muted">{{{{frameKind}}}}</span><span class="chip {{{{tCheckClass}}}}" style="margin-left:auto">{{{{tCheck}}}}</span></div>
                    <div class="mono" style="background:#0f1a2a;color:#d6e4f5;padding:8px 12px">{{{{tFrame}}}}</div>
                    <sc-if value="{{{{tShow}}}}" hint-placeholder-val="{{{{true}}}}"><div style="display:flex;gap:6px;flex-wrap:wrap;padding:8px 12px;font-size:13px"><span class="muted" style="font-size:12px">Home Assistant will read</span><sc-for list="{{{{tVals}}}}" as="v" hint-placeholder-count="2"><span class="chip grey" style="font-size:12px"><b>{{{{v.k}}}}</b> {{{{v.v}}}}</span></sc-for></div></sc-if>
                    <sc-if value="{{{{tBad}}}}" hint-placeholder-val="{{{{false}}}}"><div style="padding:8px 12px;font-size:13px;color:#b42318;background:#fde8e6">{{{{tMsg}}}} – no values shown. Send it anyway to test how Home Assistant handles a broken telegram.</div></sc-if>
                  </div>
                  <details style="font-size:12.5px"><summary style="cursor:pointer" class="muted">More fields (learn_button) · profile teach-in (4BS)</summary><div style="display:flex;gap:10px;align-items:center;margin-top:8px"><label style="display:flex;gap:6px;align-items:center"><input type="checkbox"> learn button pressed</label><button class="btn" style="min-height:28px;padding:3px 10px">Profile teach-in (4BS)</button><button class="btn" style="min-height:28px;padding:3px 10px;color:#b42318">Delete</button></div></details>
                </div></td></tr></sc-if>
              <tr><td class="mono">{{{{a2}}}}</td><td><b>Dimmable light</b>{HINT_('controlled by HA')}</td><td>light · <span class="mono">A5-38-08</span></td><td><span style="{{{{haStyle}}}}">{{{{inHaN}}}}</span></td><td class="muted">only when triggered</td><td class="muted">–</td><td><button class="btn" style="min-height:28px;padding:3px 10px">Send</button> <span class="muted">▾</span></td></tr>
              <tr><td class="mono">{{{{a3}}}}</td><td><b>Cover</b>{HINT_('controlled by HA')}</td><td>cover · <span class="mono">G5-3F-7F</span></td><td><span style="{{{{haStyle}}}}">{{{{inHaN}}}}</span></td><td class="muted">only when triggered</td><td class="muted">–</td><td><button class="btn" style="min-height:28px;padding:3px 10px">Send</button> <span class="muted">▾</span></td></tr>
              <tr><td class="mono">{{{{a4}}}}</td><td><b>Heating / cooling</b>{HINT_('controlled by HA')}</td><td>climate · <span class="mono">A5-10-06</span></td><td><span style="{{{{haStyle}}}}">{{{{inHaN}}}}</span></td><td class="muted">only when triggered</td><td class="muted">–</td><td><button class="btn" style="min-height:28px;padding:3px 10px">Send</button> <span class="muted">▾</span></td></tr>
              <tr><td class="mono">{{{{a6}}}}</td><td><b>Motion</b></td><td>binary_sensor · <span class="mono">A5-07-01</span></td><td><span style="{{{{haStyle}}}}">{{{{inHaN}}}}</span></td><td class="muted">only when triggered</td><td class="muted">–</td><td><button class="btn" style="min-height:28px;padding:3px 10px">Send</button> <span class="muted">▾</span></td></tr>
              <tr><td class="mono">{{{{a7}}}}</td><td><b>4-way wall switch</b></td><td>binary_sensor · <span class="mono">F6-02-01</span></td><td><span style="{{{{haStyle}}}}">{{{{inHaN}}}}</span></td><td class="muted">only when triggered</td><td class="muted">–</td><td style="white-space:nowrap"><button class="btn" style="min-height:28px;padding:3px 8px">A0</button><button class="btn" style="min-height:28px;padding:3px 8px">A1</button><button class="btn" style="min-height:28px;padding:3px 8px">B0</button><button class="btn" style="min-height:28px;padding:3px 8px">B1</button></td></tr>
              <tr><td class="mono">{{{{a8}}}}</td><td><b>Window contact</b></td><td>sensor · <span class="mono">F6-10-00</span></td><td><span style="{{{{haStyle}}}}">{{{{inHaN}}}}</span></td><td class="muted">only when triggered</td><td class="muted">–</td><td style="white-space:nowrap"><button class="btn" style="min-height:28px;padding:3px 8px">closed</button><button class="btn" style="min-height:28px;padding:3px 8px">tilted</button><button class="btn" style="min-height:28px;padding:3px 8px">open</button></td></tr>
            </tbody>
          </table>
        </section>

        <section class="card" style="padding:14px 16px;display:flex;flex-direction:column;gap:10px">
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 class="h3">Scenarios</h2><span class="chip info">new</span><span class="muted" style="font-size:12px;flex:1">A sequence of telegrams with pauses – repeatable tests for automations</span><button class="btn">+ New scenario</button><button class="btn">Replay a telegram file …</button></div>
          <table style="width:100%;border-collapse:collapse">
            <thead><tr><th>Scenario</th><th>Steps</th><th>Last run</th><th></th></tr></thead>
            <tbody>
              <tr><td><b>Coming home</b></td><td style="font-size:12.5px">Window contact closed → 2 s → Motion on → 1 s → Wall switch A0 → expect <span class="mono">light.light</span> = on</td><td>{{{{scenLast}}}}</td><td><button class="btn primary" style="min-height:28px;padding:3px 10px" onClick="{{{{runScen}}}}">Run</button></td></tr>
              <tr><td><b>Frost night</b></td><td style="font-size:12.5px">Temperature 4 °C every 60 s for 10 min → expect heating target ≥ 7 °C</td><td class="muted">never</td><td><button class="btn" style="min-height:28px;padding:3px 10px">Run</button></td></tr>
              <tr><td><b>Recorded: 03.12. evening</b></td><td style="font-size:12.5px">412 telegrams from <span class="mono">enocean_telegrams.jsonl</span>, original timing ×10</td><td class="muted">never</td><td><button class="btn" style="min-height:28px;padding:3px 10px">Run</button></td></tr>
            </tbody>
          </table>
        </section>
        <p class="muted" style="font-size:12px;margin:0;line-height:1.5"><b>Profile teach-in</b> is what a sensor sends to announce what it is; <b>ELTAKO teach-in</b> is what a sender sends so that an actuator takes it into its memory. Simulated devices appear on every other page with the tag <span class="chip info">simulated</span>.</p>
      </section>
    </div>'''


SIM_JS = '''  constructor(p){ super(p); this.state = { gw: 'lan', active: true, taken: false, open: 'temp', t: 21.5, h: 45, int: 0, dbm: -65, sent: null, shared: true, scen: null }; }
  renderVals() {
    const s = this.state;
    const G = { lan: { name: 'Simulated LAN gateway', type: 'mgw-lan · ESP3', id: '1', base: 'FF-C0-01-00', path: 'simulator-1', addr: 'wireless, inside the base id range', pre: 'FF-C0-01-0', spre: 'FF-C0-01-8', radio: true },
                usb: { name: 'Simulated USB300', type: 'enocean-usb300 · ESP3', id: '2', base: 'FF-C0-02-00', path: 'simulator-2', addr: 'wireless, inside the base id range', pre: 'FF-C0-02-0', spre: 'FF-C0-02-8', radio: true },
                fam: { name: 'Simulated FAM14', type: 'fam14 · ESP2', id: '3', base: 'FF-C0-03-00', path: 'simulator-3', addr: 'local (00-00-00-xx), senders 00-00-B0-xx', pre: '00-00-00-0', spre: '00-00-B0-0', radio: false } };
    const g = G[s.gw], on = 'background:#e6eef8;border:2px solid #1d5aa6', off = 'background:#fff;border:1px solid #c9d2de';
    const ir = (v, lo, hi) => v >= lo && v <= hi, bad = [];
    if (!ir(s.t, -20, 60)) bad.push('temperature ' + s.t + ' °C is outside −20 … 60 °C');
    if (!ir(s.h, 0, 100)) bad.push('humidity ' + s.h + ' % is outside 0 … 100 %');
    const db1 = Math.max(0, Math.min(255, Math.round((s.t + 20) * 250 / 80))), db2 = Math.max(0, Math.min(255, Math.round(s.h * 250 / 100)));
    const data = [0, db2, db1, 0x0A], idb = g.pre.split('-').map(x => parseInt(x, 16)); idb[3] = idb[3] + 5;
    const frame = g.radio ? this.esp3(0xA5, data, idb, 0, Math.abs(s.dbm)) : this.esp2(0x0B, 7, data, idb, 0);
    const conf = s.taken ? '8' : '0', inHa = (ent, st) => s.taken ? ent + ' = ' + st : 'not configured';
    const v = {
      bannerStyle: s.active ? 'background:#f6f4fb' : 'background:#fff8ec;border-color:#f0b35a', activeChip: s.active ? 'info' : 'warn', activeLabel: s.active ? 'simulation active' : 'simulation deactivated',
      activeAction: s.active ? 'Deactivate simulation' : 'Activate simulation', toggleActive: () => this.setState({ active: !s.active }),
      confCount: s.taken ? '24' : '0', repCount: s.int ? '1' : '0', notTaken: !s.taken, takeAll: () => this.setState({ taken: true }),
      lanConf: conf, usbConf: conf, famConf: conf,
      pick_lan: () => this.setState({ gw: 'lan' }), pick_usb: () => this.setState({ gw: 'usb' }), pick_fam: () => this.setState({ gw: 'fam' }),
      gs_lan: s.gw === 'lan' ? on : off, gs_usb: s.gw === 'usb' ? on : off, gs_fam: s.gw === 'fam' ? on : off,
      gName: g.name, gType: g.type, gId: g.id, gBase: g.base, gPath: g.path, gAddr: g.addr, isRadio: g.radio, isBus: !g.radio,
      dbm: String(s.dbm), setDbm: (e) => this.setState({ dbm: this.num(e, s.dbm) }),
      sharedNote: s.shared ? 'The sensors of the LAN gateway are also heard by the USB300 (at its own signal) – Radio reception gets something to compare.' : 'Every gateway only hears its own devices.',
      toggleShared: () => this.setState({ shared: !s.shared }),
      a1: g.pre + '1', a2: g.pre + '2', a3: g.pre + '3', a4: g.pre + '4', a5: g.pre + '5', a6: g.pre + '6', a7: g.pre + '7', a8: g.pre + '8', s1: g.spre + '1',
      haStyle: s.taken ? 'font-family:Roboto Mono,monospace;font-size:12px' : 'font-size:11px;font-weight:500;border-radius:999px;padding:2px 8px;background:#fff3e0;color:#9a4a00;white-space:nowrap', inHa1: inHa('light.light', 'on'), inHa5: inHa('sensor.temperature', s.t + ' °C'), inHaN: inHa('…', 'unknown'),
      openLight: s.open === 'light', openTemp: s.open === 'temp', exLight: () => this.setState({ open: s.open === 'light' ? null : 'light' }), exTemp: () => this.setState({ open: s.open === 'temp' ? null : 'temp' }),
      tempRowBg: s.open === 'temp' ? '#f4f8fd' : 'transparent',
      tT: String(s.t), tH: String(s.h), setT: (e) => this.setState({ t: this.num(e, s.t) }), setH: (e) => this.setState({ h: this.num(e, s.h) }), setInt: (e) => this.setState({ int: this.num(e, 0) }),
      preset: (e) => { const p = { room: [21.5, 45], bath: [24, 85], frost: [4, 70] }[this.str(e)]; if (p) this.setState({ t: p[0], h: p[1] }); },
      tBorder: ir(s.t, -20, 60) ? '' : 'border-color:#b42318;background:#fff7f6', hBorder: ir(s.h, 0, 100) ? '' : 'border-color:#b42318;background:#fff7f6',
      frameKind: g.radio ? 'ESP3 radio frame incl. ' + s.dbm + ' dBm' : 'ESP2 frame on the bus', tFrame: frame,
      tShow: !bad.length, tBad: !!bad.length, tMsg: bad.join(' · '), tCheck: bad.length ? 'out of range' : 'valid', tCheckClass: bad.length ? 'bad' : 'ok',
      tVals: [{ k: 'temperature', v: (db1 * 80 / 250 - 20).toFixed(1) + ' °C' }, { k: 'humidity', v: (db2 * 100 / 250).toFixed(1) + ' %' }],
      repLabel: s.int ? 'every ' + s.int + ' s' : 'only when triggered', lastSent: s.sent || '–', sendTemp: () => this.setState({ sent: '22:43:' + String(10 + Math.floor(Math.random() * 40)) }),
      scenLast: s.scen || 'never', runScen: () => this.setState({ scen: 'just now · ✓ light.light = on' })
    };
    return v;
  }'''


page('XSimulation.dc.html', 'simulation', 'Simulation', 'Gateways and devices without hardware - define values and trigger telegrams',
     '<button class="btn primary">✦ Create starter set</button>', SIM_BODY, SIM_JS + HELPERS, h=1700)
