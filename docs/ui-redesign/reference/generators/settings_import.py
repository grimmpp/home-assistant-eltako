# Import / export of the general settings on the settings page. Exec'd after sim_send.py.

def _entry2(file):
    for f, params in PAGES:
        if f == file:
            return params

# key, group, label, current, imported, kind: change|same|locked|invalid|secret|unknown, note
ROWS = [
    ('ts_en', 'Timeseries', 'Export telegrams to InfluxDB', 'off', 'on', 'change', ''),
    ('ts_url', 'Timeseries', 'InfluxDB URL', '–', 'http://influxdb:8086', 'change', ''),
    ('ts_org', 'Timeseries', 'Organization', '–', 'eltako', 'change', ''),
    ('ts_tok', 'Timeseries', 'API token', '•••• (set)', 'not in the file', 'secret', 'tokens are never exported – the current one is kept'),
    ('gf_url', 'Timeseries', 'Grafana URL', '–', 'http://grafana:3000', 'change', ''),
    ('tl_rot', 'Telegram recording', 'Rotate after (days)', '7', '14', 'change', ''),
    ('tl_max', 'Telegram recording', 'Max. log file size (MB)', '10', '2048', 'invalid', 'outside 0.1 … 1024 – not applied'),
    ('tl_buf', 'Telegram recording', 'Live buffer size', '500', '500', 'same', ''),
    ('pnp', 'Plug & play', 'Plug & play enabled', 'off', 'on', 'change', ''),
    ('ll_unk', 'Log levels', 'Unknown devices', 'WARNING', 'INFO', 'change', ''),
    ('ui_menu', 'Web UI', 'Menu position', 'Side', 'Top', 'change', ''),
    ('ui_fe', 'Web UI', 'Web ui enabled', 'on', 'off', 'locked', 'only in configuration.yaml – skipped'),
    ('unk', '–', 'eltako_beta_feature', '–', 'true', 'unknown', 'not a setting of 2.2.3 – ignored'),
]
CHIP = {'change': ('info', 'changes'), 'same': ('grey', 'same'), 'locked': ('grey', 'locked'), 'invalid': ('bad', 'invalid'),
        'secret': ('grey', 'kept'), 'unknown': ('grey', 'ignored')}

def imp_row(k, group, label, cur, new, kind, note):
    cls, txt = CHIP[kind]
    sel = kind == 'change'
    box = (f'<input type="checkbox" checked onChange="{{{{t_{k}}}}}" aria-label="Apply {label}">' if sel
           else '<input type="checkbox" disabled aria-label="cannot be applied">')
    hide = f' style="{{{{h_{k}}}}}"' if kind in ('same',) else ''
    newcell = f'<b>{new}</b>' if kind == 'change' else (f'<span style="color:#b42318">{new}</span>' if kind == 'invalid' else f'<span class="muted">{new}</span>')
    return (f'<tr{hide}><td>{box}</td><td class="muted" style="font-size:12px">{group}</td><td>{label}</td>'
            f'<td class="mono" style="font-size:12px">{cur}</td><td class="mono" style="font-size:12px">{newcell}</td>'
            f'<td><span class="chip {cls}">{txt}</span>' + (f'<span class="muted" style="display:block;font-size:11.5px">{note}</span>' if note else '') + '</td></tr>')

SEL_KEYS = [r[0] for r in ROWS if r[5] == 'change']

MODAL = f'''
    <sc-if value="{{{{impOpen}}}}" hint-placeholder-val="{{{{false}}}}">
      <div style="position:fixed;inset:0;background:rgba(20,30,45,.55);display:flex;align-items:center;justify-content:center;z-index:30;padding:20px">
        <div role="dialog" aria-label="Import settings" style="width:860px;max-width:100%;max-height:94vh;overflow:auto;background:#fff;border-radius:16px;box-shadow:0 20px 60px rgba(0,0,0,.3);display:flex;flex-direction:column">
          <div style="display:flex;gap:10px;align-items:center;padding:18px 22px 10px;border-bottom:1px solid #eef1f5">
            <h2 style="margin:0;font-size:20px;font-weight:500;flex:1">Import settings</h2>
            <ol style="display:flex;gap:6px;list-style:none;margin:0;padding:0;font-size:12px">
              <li class="chip" style="{{{{st1}}}}">1 File</li><li class="chip" style="{{{{st2}}}}">2 Check</li><li class="chip" style="{{{{st3}}}}">3 Done</li>
            </ol>
            <button class="btn" onClick="{{{{closeImp}}}}" aria-label="Close">×</button>
          </div>

          <sc-if value="{{{{sPick}}}}" hint-placeholder-val="{{{{true}}}}">
            <div style="padding:18px 22px;display:flex;flex-direction:column;gap:14px">
              <p class="muted" style="margin:0;font-size:13.5px">Takes the general settings over from another installation or from a backup. You see every change before anything is applied – devices and gateways are not touched.</p>
              <button onClick="{{{{pickFile}}}}" style="font:inherit;cursor:pointer;border:2px dashed #9fb4cf;border-radius:12px;background:#f6f9fd;padding:26px;text-align:center;display:flex;flex-direction:column;gap:6px;align-items:center">
                <span style="font-size:15px;font-weight:500">Drop a file here or choose one</span>
                <span class="muted" style="font-size:12.5px"><span class="mono">eltako-settings-*.json</span> · <span class="mono">eltako-backup-*.yaml</span> (its <span class="mono">general_settings</span> section) · <span class="mono">configuration.yaml</span> snippet</span>
              </button>
              <details style="font-size:13px"><summary style="cursor:pointer" class="muted">… or paste JSON / YAML</summary>
                <textarea class="mono" rows="5" style="width:100%;box-sizing:border-box;margin-top:8px;border:1px solid #c9d2de;border-radius:8px;padding:8px;font-size:12px">general_settings:
  timeseries_enabled: true
  timeseries_url: http://influxdb:8086
  telegram_log_rotate_days: 14</textarea></details>
              <div style="display:flex;gap:8px;align-items:center;padding:10px 12px;border-radius:10px;background:#f6f8fb;font-size:12.5px"><span style="flex:1">Tip: export the current settings first, then you can go back at any time.</span><button class="btn" style="min-height:32px;padding:4px 10px" onClick="{{{{openExp}}}}">Export settings</button></div>
            </div>
          </sc-if>

          <sc-if value="{{{{sCheck}}}}" hint-placeholder-val="{{{{false}}}}">
            <div style="padding:16px 22px;display:flex;flex-direction:column;gap:12px">
              <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:13px">
                <span class="mono" style="background:#f6f8fb;border-radius:8px;padding:5px 9px">eltako-settings-2026-11-28.json</span>
                <span class="muted">from integration 2.2.1 · 13 entries</span>
                <span class="chip info">8 changes</span><span class="chip bad">1 invalid</span><span class="chip grey">1 locked</span><span class="chip grey">1 kept</span><span class="chip grey">1 ignored</span>
                <label style="margin-left:auto;display:flex;gap:6px;align-items:center"><input type="checkbox" checked onChange="{{{{toggleOnly}}}}"> hide unchanged</label>
              </div>
              <section style="border:1px solid #dce2ea;border-radius:10px;overflow:auto">
                <table style="width:100%;border-collapse:collapse">
                  <thead><tr><th></th><th>Group</th><th>Setting</th><th>Now</th><th>In the file</th><th>Result</th></tr></thead>
                  <tbody>{''.join(imp_row(*r) for r in ROWS)}</tbody>
                </table>
              </section>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;font-size:13px">
                <label style="display:flex;gap:8px;align-items:flex-start;padding:10px 12px;border:1px solid #dce2ea;border-radius:10px"><input type="checkbox" onChange="{{{{toggleReset}}}}"><span><b>Reset settings missing in the file to their default</b><span class="muted" style="display:block;font-size:12px">Off: settings the file does not mention stay as they are.</span></span></label>
                <div style="padding:10px 12px;border:1px solid #dce2ea;border-radius:10px"><b>What happens</b><span class="muted" style="display:block;font-size:12px">{{{{applyNote}}}}</span></div>
              </div>
            </div>
          </sc-if>

          <sc-if value="{{{{sDone}}}}" hint-placeholder-val="{{{{false}}}}">
            <div style="padding:18px 22px;display:flex;flex-direction:column;gap:12px">
              <div style="display:flex;gap:12px;align-items:center;padding:12px 14px;border-radius:12px;background:#f4fbf6;border:1px solid #9fd3ad">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#2e8540" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 9.5"/></svg>
                <div style="flex:1"><b style="font-size:15px">{{{{doneTitle}}}}</b><div class="muted" style="font-size:12.5px">Applied live – no restart of Home Assistant needed.</div></div>
              </div>
              <ul style="margin:0;padding-left:20px;font-size:13px;line-height:1.7">
                <li>Telegram logger restarted with the new rotation (14 days)</li>
                <li>InfluxDB export started – first batch within 5 s · <a href="XStatistics.dc.html">Statistics › Grafana</a></li>
                <li>Menu position switched to <b>Top</b> for this browser and as the default</li>
                <li>Not applied: <b>Max. log file size</b> (2048 is outside 0.1 … 1024), <b>Web ui enabled</b> (locked)</li>
              </ul>
              <div style="display:flex;gap:8px;align-items:center;padding:10px 12px;border-radius:10px;background:#f6f8fb;font-size:12.5px"><span style="flex:1">The previous settings were kept as a snapshot.</span><button class="btn" style="min-height:32px;padding:4px 10px" onClick="{{{{undo}}}}">Undo import</button></div>
            </div>
          </sc-if>

          <div style="display:flex;gap:10px;justify-content:flex-end;align-items:center;padding:12px 22px 18px;border-top:1px solid #eef1f5">
            <sc-if value="{{{{sCheck}}}}" hint-placeholder-val="{{{{false}}}}"><button class="btn" onClick="{{{{back}}}}" style="margin-right:auto">Back</button></sc-if>
            <button class="btn" onClick="{{{{closeImp}}}}">{{{{closeLabel}}}}</button>
            <sc-if value="{{{{sCheck}}}}" hint-placeholder-val="{{{{false}}}}"><button class="btn primary" onClick="{{{{apply}}}}" style="{{{{applyStyle}}}}">{{{{applyLabel}}}}</button></sc-if>
          </div>
        </div>
      </div>
    </sc-if>
    <sc-if value="{{{{expOpen}}}}" hint-placeholder-val="{{{{false}}}}">
      <div style="position:fixed;inset:0;background:rgba(20,30,45,.55);display:flex;align-items:center;justify-content:center;z-index:31;padding:20px">
        <div role="dialog" aria-label="Export settings" style="width:500px;max-width:100%;background:#fff;border-radius:16px;box-shadow:0 20px 60px rgba(0,0,0,.3);padding:22px 24px;display:flex;flex-direction:column;gap:12px">
          <h2 style="margin:0;font-size:20px;font-weight:500">Export settings</h2>
          <p class="muted" style="margin:0;font-size:13.5px">All general settings of this integration as one file – values from the web UI and from <code>configuration.yaml</code>, each marked with its source.</p>
          <label style="display:flex;gap:8px;align-items:flex-start;font-size:13px"><input type="checkbox"><span><b>Include tokens</b> (InfluxDB, Grafana)<span class="muted" style="display:block;font-size:12px">Off by default – the file can then be shared safely.</span></span></label>
          <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:#5b6878">Format<select style="font:inherit;font-size:13px;padding:7px 8px;border:1px solid #c9d2de;border-radius:8px"><option>JSON</option><option>YAML (configuration.yaml snippet)</option></select></label>
          <div class="mono" style="font-size:12px;background:#f6f8fb;border-radius:8px;padding:8px 10px">eltako-settings-2026-12-03.json</div>
          <div style="display:flex;gap:10px;justify-content:flex-end"><button class="btn" onClick="{{{{closeExp}}}}">Close</button><button class="btn primary" onClick="{{{{closeExp}}}}">Download</button></div>
        </div>
      </div>
    </sc-if>'''

st = _entry2('XSettings.dc.html')
st['actions'] = st['actions'].replace('<button class="btn">Export configuration</button>',
    '<button class="btn" onClick="{{openExp}}">Export settings</button><button class="btn primary" onClick="{{openImp}}">Import settings …</button>')
st['body'] = st['body'] + MODAL
sel_init = ', '.join(f"{k}: true" for k in SEL_KEYS)
toggles = ' '.join(f"v.c_{k} = !!sel.{k}; v.t_{k} = () => this.setState({{ sel: Object.assign({{}}, sel, {{ {k}: !sel.{k} }}) }});" for k in SEL_KEYS)
st['script'] = st['script'].replace("this.state = { nav: 'side' };",
    "this.state = { nav: 'side', imp: false, step: 'pick', exp: false, only: true, reset: false, sel: { " + sel_init + " } };")
st['script'] = st['script'].replace('''    return { navSide: side,''', '''    const s = this.state, sel = s.sel, n = Object.values(sel).filter(Boolean).length;
    const act = 'background:#1d5aa6;color:#fff', pas = 'background:#eef1f5;color:#384656';
    const v = {
      impOpen: s.imp, openImp: () => this.setState({ imp: true, step: 'pick', exp: false }), closeImp: () => this.setState({ imp: false }),
      expOpen: s.exp, openExp: () => this.setState({ exp: true }), closeExp: () => this.setState({ exp: false }),
      sPick: s.step === 'pick', sCheck: s.step === 'check', sDone: s.step === 'done',
      st1: s.step === 'pick' ? act : pas, st2: s.step === 'check' ? act : pas, st3: s.step === 'done' ? act : pas,
      pickFile: () => this.setState({ step: 'check' }), back: () => this.setState({ step: 'pick' }), apply: () => this.setState({ step: 'done', nav: sel.ui_menu ? 'top' : s.nav }), undo: () => this.setState({ step: 'pick', imp: false, nav: 'side' }),
      onlyChanges: s.only, toggleOnly: () => this.setState({ only: !s.only }), h_tl_buf: s.only ? 'display:none' : '',
      toggleReset: () => this.setState({ reset: !s.reset }),
      applyLabel: n ? 'Apply ' + n + ' setting' + (n === 1 ? '' : 's') : 'Nothing selected', applyStyle: n ? '' : 'opacity:.4;pointer-events:none',
      applyNote: (n ? n + ' selected settings are written and applied live (telegram logger and InfluxDB export restart by themselves).' : 'Nothing is selected.') + (s.reset ? ' All other settings go back to their default.' : ' All other settings stay as they are.'),
      doneTitle: n + ' setting' + (n === 1 ? '' : 's') + ' imported', closeLabel: s.step === 'done' ? 'Close' : 'Cancel'
    };
    ''' + toggles + '''
    return Object.assign(v, { navSide: side,''')
st['script'] = st['script'].replace("pvX: side ? 4 : 4, pvY: side ? 4 : 4, pvW: side ? 14 : 56, pvH: side ? 32 : 8 };", "pvX: side ? 4 : 4, pvY: side ? 4 : 4, pvW: side ? 14 : 56, pvH: side ? 32 : 8 });")
# 'side' is computed from state.nav before the new block, keep that order
