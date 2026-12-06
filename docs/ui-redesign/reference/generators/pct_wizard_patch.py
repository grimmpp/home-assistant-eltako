exec(open('/home/claude/gen/pct_data.py').read().split("if __name__")[0])
from collections import OrderedDict
f='/home/claude/design/project/WizardPct14.dc.html'; s=open(f).read()
a=s.index('      <sc-if value="{{preview}}" hint-placeholder-val="{{true}}">\n      <div style="display:flex;align-items:center;gap:12px;padding:10px 14px')
b=s.index('          </sc-if>\n    </div>\n    <div style="padding:14px 28px;border-top')+len('          </sc-if>\n')
FI='<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1d5aa6" stroke-width="1.8" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/></svg>'
status={'EG':'<span style="color:#2e8540;font-size:12px;font-weight:500">✓ same FAM14 as gateway 0</span>',
        '1.OG':'<span style="color:#1d5aa6;font-size:12px;font-weight:500">new bus – becomes gateway 1</span>',
        '2.OG':'<span style="color:#9a4a00;font-size:12px;font-weight:500">already imported as gateway 4</span>'}
files=''.join(f'<button onClick="{{{{pick{i}}}}}" style="{{{{fs{i}}}}};font:inherit;text-align:left;cursor:pointer;border-radius:10px;padding:8px 12px;display:flex;align-items:center;gap:10px">{FI}<span style="flex:1"><b style="font-size:13.5px">{bb["file"]}</b><span class="muted" style="display:block;font-size:12px">Bus {bb["floor"]} · FAM14 <span class="mono">{bb["base"]}</span> · {len(bb["modules"])} modules · {bb["total"]} devices</span></span>{status[bb["floor"]]}</button>' for i,bb in enumerate(BUSES))
def table(i,bb):
    rows=[]; groups=OrderedDict()
    for m in bb['modules']: groups.setdefault(m['name'],[]).append(m)
    for name,ms in groups.items():
        addrs=', '.join(str(m['addr']) for m in ms)
        if name in ('FGW14','FTD14'):
            becomes='<span class="muted">skipped – bus gateway / duplicator</span>'; names='–'
        else:
            cat=CATALOG[name]; n=sum(m['rng'] for m in ms)
            becomes=f'{n} × {cat[0]} <span class="mono muted" style="font-size:11px">{cat[1]}</span>'
            labels=[]
            for m in ms:
                if m['desc']: labels.append(m['desc'])
                labels += [c['label'] for c in m['channels'] if c['label'] and c['label']!=m['desc']]
            names=(', '.join(labels[:7])+(' …' if len(labels)>7 else '')) if labels else ('16 groups each' if name=='FD2G14' else '<span class="muted">no names in the export</span>')
        rows.append(f'<tr><td><b>{name}</b>{" ×"+str(len(ms)) if len(ms)>1 else ""}</td><td class="mono" style="font-size:12px">{addrs}</td><td>{becomes}</td><td style="font-size:12.5px">{names}</td></tr>')
    rows.append(f'<tr><td><b>{len(bb["sensors"])} sensors</b> <span class="muted">from FHK14 memories</span></td><td class="mono" style="font-size:12px">{", ".join(x["id"] for x in bb["sensors"][:3])}{" …" if len(bb["sensors"])>3 else ""}</td><td>{len(bb["sensors"])} × sensor <span class="mono muted" style="font-size:11px">A5-04-02</span></td><td style="font-size:12.5px">Humidity Temperature Sensor …</td></tr>')
    rows.append(f'<tr><td><b>{len(bb["buttons"])} push buttons</b> <span class="muted">from memories</span></td><td class="mono" style="font-size:12px">{", ".join(x["id"] for x in bb["buttons"])}</td><td>{len(bb["buttons"])} × binary_sensor <span class="mono muted" style="font-size:11px">F6-02-01</span></td><td style="font-size:12.5px">Button …</td></tr>')
    n_cov=sum(m['rng'] for m in bb['modules'] if m['name']=='FSB14')
    warns=['<div class="warn"><span style="flex:1"><b>FGW14</b> (address 1) and <b>FTD14</b> (address 3) are on this bus – a PCT14 file describes one bus, they are not imported as gateways.</span><a href="WizardBusGateway.dc.html" style="font-size:13px">Add FGW14 as gateway</a></div>',
           f'<div class="warn"><span style="flex:1"><b>{n_cov} shutter channels</b> have no travel time in the export – 25 s is used for now.</span><a href="WizardCover.dc.html" style="font-size:13px">Measure later</a></div>']
    for u in bb['unknown']:
        warns.append(f'<div class="warn"><span style="flex:1">Sender <b class="mono">{u["id"]}</b> in <b>{u["module"]}</b> has an unknown address class – not imported.</span><a href="WizardSender.dc.html" style="font-size:13px">Identify</a></div>')
    if bb['floor']=='2.OG':
        warns.insert(0,'<div class="warn" style="background:#fdf2f1;border-color:#f3b7b0"><span style="flex:1"><b>This bus was imported before</b> as FAM14 FF-D0-30-00 (gateway 4) with 66 devices. Importing again changes nothing unless you choose “Replace”.</span></div>')
    cards=f'''<div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px">
        <div style="border:1px solid #dce2ea;border-radius:10px;padding:8px 12px"><div style="font-size:21px;font-weight:500">{len(bb["modules"])}</div><div class="muted" style="font-size:12px">bus modules</div></div>
        <div style="border:1px solid #dce2ea;border-radius:10px;padding:8px 12px"><div style="font-size:21px;font-weight:500">{len(bb["entities"])}</div><div class="muted" style="font-size:12px">lights, shutters, heating, weather</div></div>
        <div style="border:1px solid #dce2ea;border-radius:10px;padding:8px 12px"><div style="font-size:21px;font-weight:500">{len(bb["sensors"])+len(bb["buttons"])}</div><div class="muted" style="font-size:12px">sensors &amp; push buttons</div></div>
        <div style="border:1px solid #f0b35a;border-radius:10px;padding:8px 12px;background:#fff8ec"><div style="font-size:21px;font-weight:500;color:#b25e00">{len(warns)}</div><div class="muted" style="font-size:12px">notes</div></div></div>'''
    return f'''<sc-if value="{{{{f{i}}}}}" hint-placeholder-val="{{{{{'true' if i==0 else 'false'}}}}}">
      {cards}
      <div style="border:1px solid #dce2ea;border-radius:12px;overflow:auto;max-height:290px">
        <table style="width:100%;border-collapse:collapse">
          <thead><tr><th>PCT14 device</th><th>Bus addresses</th><th>Becomes in Home Assistant</th><th>Names from PCT14</th></tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
      </div>
      <div style="display:flex;flex-direction:column;gap:6px">{''.join(warns)}</div>
      </sc-if>'''
new=f'''      <sc-if value="{{{{preview}}}}" hint-placeholder-val="{{{{true}}}}">
      <div style="display:flex;align-items:center;gap:10px"><b style="font-size:14px">3 files · 3 buses · 197 devices</b><span class="muted" style="font-size:12.5px">one FAM14 per file – each file becomes its own gateway</span><button class="btn" onClick="{{{{reset}}}}" style="min-height:32px;padding:4px 12px;margin-left:auto">Other files</button></div>
      <div style="display:flex;flex-direction:column;gap:6px">{files}</div>
      {''.join(table(i,bb) for i,bb in enumerate(BUSES))}
      <fieldset style="border:0;margin:0;padding:0;display:flex;gap:18px;align-items:center;font-size:14px">
        <legend style="float:left;font-weight:500;margin-right:12px">Gateway 4 already has 66 devices of bus 2.OG:</legend>
        <label style="display:flex;gap:6px"><input type="radio" name="merge" checked> Add new ones, keep existing</label>
        <label style="display:flex;gap:6px"><input type="radio" name="merge"> Replace with the files</label>
      </fieldset>
          </sc-if>
'''
s=s[:a]+new+s[b:]
s=s.replace('Drop the PCT14 export here','Drop the PCT14 exports here')
s=s.replace('The XML file PCT14 exports for one FAM14 bus. Nothing is changed yet – you see a preview first.','One XML file per FAM14 bus – several files at once are fine (e.g. EG, 1.OG, 2.OG). Nothing is changed yet – you see a preview first.')
s=s.replace('Choose file …</button>','Choose files …</button>')
s=s.replace("this.state = { up: true };","this.state = { up: true, f: 0 };")
s=s.replace("const up = this.state.up;","const up = this.state.up, sel = 'background:#eef4fb;border:2px solid #1d5aa6', uns = 'background:#fff;border:1px solid #dce2ea';")
s=s.replace("choose: () => this.setState({ up: false }), reset: () => this.setState({ up: true }) };",
 "choose: () => this.setState({ up: false }), reset: () => this.setState({ up: true }),\n      f0: this.state.f === 0, f1: this.state.f === 1, f2: this.state.f === 2,\n      pick0: () => this.setState({ f: 0 }), pick1: () => this.setState({ f: 1 }), pick2: () => this.setState({ f: 2 }),\n      fs0: this.state.f === 0 ? sel : uns, fs1: this.state.f === 1 ? sel : uns, fs2: this.state.f === 2 ? sel : uns };")
open(f,'w').write(s)
print('ok')
