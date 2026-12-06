# ------------------------------------------------------------------ help (structure of the existing help page)
PANEL = [('Simple view', 'Everyday view of your devices, grouped by room. Add devices, edit names and operate them.', 'Main.dc.html', 'Getting started – example setup'),
         ('Overview', 'How the installation is doing, what needs attention, gateways and Plug & Play.', 'XOverview.dc.html', 'Gateways, Plug & Play'),
         ('Devices', 'Configure devices and gateways, inspect bus relations, teach in senders, import and export.', 'Expert.dc.html', 'Supported devices and EEPs'),
         ('Gateways', 'Port, protocol, base ID, traffic and which gateway sends for which device.', 'XGateways.dc.html', 'Multiple gateways'),
         ('Live telegrams', 'Incoming and outgoing telegrams with decoded values and filters; send telegrams.', 'XTelegrams.dc.html', 'Telegram logging and analysis'),
         ('Radio coverage', 'Signal strength and repeater share per device; one telegram as every gateway heard it.', 'XCoverage.dc.html', 'Finding a good place for a gateway'),
         ('Statistics', 'Activity, unknown senders and reporting frequency of configured devices.', 'XStatistics.dc.html', 'Telegram logging and analysis'),
         ('Logs', 'Integration log messages and log levels per category.', 'XLogs.dc.html', 'Logging'),
         ('Device tests', 'Link reliability and cover travel times against the real hardware.', 'XTests.dc.html', 'Device tests'),
         ('Simulation', 'Virtual gateways and devices for testing without hardware.', 'XSimulation.dc.html', 'Simulation'),
         ('Settings', 'General settings of the integration – overrides of configuration.yaml.', 'XSettings.dc.html', 'Update Home Assistant configuration'),
         ('About', 'Installed version, features, entity counts and dependencies.', 'XAbout.dc.html', 'Version 2.2 – introducing version 2')]
DOCS = ['Getting started – example setup', 'Gateways', 'Lights in Home Assistant', 'Relays and switches (FSR14, FSR61 …)', 'Rocker switches and events',
        'Heating and cooling', 'Window sensor with FTS14EM', 'How to configure the FLGTF', 'Multiple gateways', 'Telegram logging and analysis',
        'Analysing telegrams with Grafana', 'Device tests', 'Simulation', 'Memory dump of the bus', 'Logging', 'Frequently asked questions']
DOT = ' &#183; '


def help_body():
    cards = ''.join(
        '        <div class="card" style="padding:12px 14px;display:flex;flex-direction:column;gap:6px">'
        f'<a href="{href}" style="font-weight:500;font-size:14px">{t}</a>'
        f'<div class="muted" style="font-size:12px;flex:1">{d}</div>'
        f'<div style="font-size:12px"><a href="{href}">Open page</a>{DOT}<span class="muted">{doc}</span></div></div>\n'
        for t, d, href, doc in PANEL)
    docs = ''.join(f'<li style="padding:5px 0;border-bottom:1px solid #eef1f5;font-size:13px"><a href="#">{d}</a></li>' for d in DOCS)
    kpi = lambda href, n, l: (f'<a href="{href}" class="card" style="padding:14px 16px;text-decoration:none;color:inherit">' if href else '<div class="card" style="padding:14px 16px">') + \
        f'<div style="font-size:24px;font-weight:500">{n}</div><div class="muted" style="font-size:13px">{l}</div>' + ('</a>' if href else '</div>')
    quick = ''.join(
        f'<a href="{h}" class="card" style="padding:12px 14px;text-decoration:none;color:inherit;border-color:#9fb4cf"><b>{t}</b><div class="muted" style="font-size:12px;margin-top:3px">{d}</div></a>'
        for h, t, d in [('WizardGateway.dc.html', 'Set up a FAM14', 'Connect, read the bus, take over all devices.'),
                        ('WizardSender.dc.html', 'Teach in a push button', 'Press it – Home Assistant does the rest.'),
                        ('WizardCover.dc.html', 'Shutter travel time', 'Measure once for exact positions.'),
                        ('WizardRestore.dc.html', 'Backup &amp; restore', 'Export the state, import it again.')])
    return f'''    <label style="display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:500">Search the help
      <input type="search" placeholder="e.g. teach in a push button, FSB14, A5-04-02, backup" style="font:inherit;font-size:15px;font-weight:400;padding:11px 14px;border:1px solid #c9d2de;border-radius:10px;background:#fff">
    </label>
    <div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px">
      {kpi('SensorPicker.dc.html', '242', 'devices' + DOT + '27 on the RS485 bus')}
      {kpi('SensorPicker.dc.html', '76', 'EEP profiles' + DOT + '64 become an entity')}
      {kpi('XGateways.dc.html', '11', 'gateways')}
      {kpi('', '7', 'platforms')}
      {kpi('', '33', 'documents')}
    </div>
    <section class="card" style="padding:12px 16px;display:flex;gap:12px;align-items:flex-start;font-size:13px">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1d5aa6" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>
      <div><b>This page is generated</b> – from the device catalog, the platform schemas, the profile registry of eltakobus and the docs directory. It always describes the version you are running.</div>
    </section>
    <section style="display:flex;flex-direction:column;gap:10px">
      <h2 class="h3">Quick start</h2>
      <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px">{quick}</div>
    </section>
    <div style="font-size:13px"><b>Contents</b>{DOT}<a href="#pages">Panel pages</a>{DOT}<a href="#docs">Documentation and tutorials</a>{DOT}<a href="#links">External links</a>{DOT}<a href="WizardBusGateway.dc.html">Supported gateways</a>{DOT}<a href="WizardBus.dc.html">Series 14 devices</a>{DOT}<a href="SensorPicker.dc.html">Sensors and EEP profiles</a></div>
    <section id="pages" style="display:flex;flex-direction:column;gap:10px">
      <h2 class="h3">Panel pages</h2>
      <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px">
{cards}      </div>
    </section>
    <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start">
      <section id="docs" class="card" style="flex:1 1 420px;padding:14px 18px"><h2 class="h3">Documentation and tutorials</h2><ul style="list-style:none;margin:6px 0 0;padding:0;columns:2;column-gap:24px">{docs}</ul></section>
      <section id="links" class="card" style="flex:1 1 300px;padding:14px 18px;display:flex;flex-direction:column;gap:6px;font-size:13px"><h2 class="h3">External links</h2>
        <a href="#">Repository on GitHub</a><a href="#">Community forum</a><a href="#">ELTAKO PCT14</a><a href="#">EnOcean Device Manager</a><a href="#">EnOcean Alliance – EEP specification</a><a href="#">ELTAKO product catalogue</a></section>
    </div>'''


page('XHelp.dc.html', 'help', 'Help', 'Documentation, tutorials and everything this integration supports', '', help_body(), h=1500)


# ------------------------------------------------------------------ about (structure of the existing about page)
def F(t, d, sw=None):
    return (t, d, sw)


AREAS = [
    ('Gateways and connection', [F('Series 14 bus gateways', 'FAM14, FGW14-USB and FTD14 over USB/RS485 – the status of every actuator on the bus is read and kept in sync.'),
                                 F('Wireless transceivers', 'FAM-USB (ESP2) and USB300 / ESP3 sticks; ESP3 telegrams are translated transparently, including the signal strength.'),
                                 F('LAN gateways', 'MGW-LAN, EUL gateway and any ESP2 gateway published over tcp – no USB pass-through needed.'),
                                 F('Several gateways in parallel', 'Devices taught into more than one gateway; every command is repeated with the sender of each gateway.'),
                                 F('Survives re-plugging and restarts', 'Auto-reconnect; a renumbered /dev/ttyUSB* is found again by the USB serial number.'),
                                 F('Gateways as repeater', 'Repeater mode (off / level 1 / level 2) switchable from Home Assistant.'),
                                 F('Reverse network bridge', 'Publishes a gateway on the network for the EnOcean Device Manager while HA keeps running.')]),
    ('Devices and entities', [F('All relevant platforms', 'light, switch, cover (incl. tilt), climate, sensor, binary_sensor, button and select.'),
                              F('Configuration in the web UI or in yaml', 'Devices created here are stored with their gateway; configuration.yaml keeps working and always wins.'),
                              F('Plug &amp; play detection', 'New gateways are probed, their bus is read and identified devices are added.', False),
                              F('Device catalog as template', 'A known device prefills EEP, sender EEP, number of addresses and the PCT14 teach-in position.'),
                              F('Teach-in buttons', 'One button entity per actuator sends the teach-in telegram.', False),
                              F('Areas and state restore', 'Devices get an area; their last state is restored after a restart.')]),
    ('Insight into the RS485 bus', [F('Passive detection of bus members', 'Polling and replies are aggregated into a table of all positions – no bus lock.'),
                                    F('Active bus scan with memory read-out', 'Shows which senders are taught into which channel with which key function.'),
                                    F('Check and teach in HA senders', 'Compares configured sender IDs with the memories and writes the missing ones.'),
                                    F('Long-term activity per address', 'How often and when an address reported – devices that never reported are highlighted.'),
                                    F('Take over unconfigured devices', 'Found on the bus, in a memory or in the stream – added with one click.')]),
    ('Telegram analysis', [F('Live view of all telegrams', 'With EEP, decoded values, device, area and entities; filterable per gateway.'),
                           F('Recording into a log file', 'JSON lines or CSV, rotating by size and age, in its own thread.', True),
                           F('Export into a time series database', 'InfluxDB with meta data as tags; Grafana dashboards included.', False),
                           F('Log levels per category', 'Incoming, outgoing, unknown, bus, polling and decode errors individually.'),
                           F('Send arbitrary telegrams', 'Built from an EEP or as raw ESP2 hex – test an actuator without configuring it.')]),
    ('Automations', [F('Events of rocker switches', 'Pressed buttons and how long – what dimming automations need.'),
                     F('Every incoming telegram as event', 'eltako_global_event_bus reports each telegram, also from unconfigured devices.'),
                     F('Send message service', 'One service per gateway sends any telegram.'),
                     F('Blueprints', 'Dimming, switching and central on/off with EnOcean rocker switches.')]),
    ('Operation and development', [F('Web UI as part of the integration', 'No extra package, no build step.'),
                                   F('Settings editable at runtime', 'Overrides win over yaml, show their origin and can be reset.'),
                                   F('Backup, restore and import', 'Export of the whole configuration; import of backups, .eodm, yaml and PCT14 – extend or replace.'),
                                   F('Device tests', 'Configuration check, teach-in, link reliability and cover travel times.', True),
                                   F('Simulation without hardware', 'Simulated FAM14, USB300 or LAN gateway with virtual devices.'),
                                   F('Standalone runtime', 'The same code runs without Home Assistant.'),
                                   F('Development container', 'A ready-to-use Home Assistant with example devices.')]),
]


def about_body():
    cols, total = [], 0
    for area, feats in AREAS:
        items = []
        for t, d, sw in feats:
            total += 1
            chip = '' if sw is None else f' <a href="XSettings.dc.html" class="chip {"ok" if sw else "grey"}" style="text-decoration:none">{"on" if sw else "off"}</a>'
            items.append(f'<div style="padding:7px 0;border-top:1px solid #eef1f5"><div style="font-size:13px;font-weight:500">{t}{chip}</div><div class="muted" style="font-size:12px">{d}</div></div>')
        cols.append(f'        <section class="card" style="padding:14px 16px"><h3 class="h3" style="margin-bottom:6px">{area}</h3>{"".join(items)}</section>')
    plats = ''.join(f'<span>{p}</span><b>{n}</b>' for p, n in [('light', 7), ('switch', 0), ('cover', 2), ('climate', 0), ('sensor', 21), ('binary_sensor', 14), ('button', 6), ('select', 4)])
    stat = lambda n, l, href='': (f'<a href="{href}" class="card" style="padding:12px 14px;text-decoration:none;color:inherit">' if href else '<div class="card" style="padding:12px 14px">') + \
        f'<div style="font-size:22px;font-weight:500">{n}</div><div class="muted" style="font-size:12px">{l}</div>' + ('</a>' if href else '</div>')
    return f'''    <section class="card" style="padding:14px 18px;display:flex;gap:12px;align-items:flex-start;border-color:#f0b35a;background:#fff8ec">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#b25e00" stroke-width="2" aria-hidden="true"><circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-3 3-5 6-5s6 2 6 5M14 20c0-2 1.5-3.5 3-3.5s4 1 4 3.5"/></svg>
      <div style="font-size:13px"><b>Community variant.</b> A community-maintained open source project (MIT license), not an official product of ELTAKO GmbH – no warranty and no official ELTAKO support. Please report problems in the issue tracker of the project.</div>
    </section>
    <section class="card" style="padding:14px 18px">
      <h2 class="h3">ELTAKO – EnOcean / ELTAKO series 14 for Home Assistant</h2>
      <p class="muted" style="margin:6px 0 0;font-size:13px">Connects ELTAKO series 14 devices (RS485 bus) and EnOcean devices in general to Home Assistant: reads the status of all bus members, controls actuators, exposes sensors and rocker switches for automations, and records and analyses the EnOcean traffic.</p>
    </section>
    <div style="display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px">
      {stat('2.2.3', 'integration' + DOT + '<span class="chip ok">latest</span>')}
      {stat('2026.11.2', 'Home Assistant')}
      {stat('2', 'gateways', 'XGateways.dc.html')}
      {stat('21', 'devices', 'Expert.dc.html')}
      {stat('54', 'entities')}
      {stat('local_push', 'IoT class')}
    </div>
    <div style="display:flex;align-items:baseline;gap:10px"><h2 class="h3">Features</h2><span class="muted" style="font-size:12px">{total} features in {len(AREAS)} areas. Optional ones show whether they are on here – switch them on the <a href="XSettings.dc.html">settings page</a>.</span></div>
    <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;align-items:start">
{chr(10).join(cols)}
    </div>
    <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;align-items:start">
      <section class="card" style="padding:14px 16px;display:flex;flex-direction:column;gap:6px;font-size:13px"><h3 class="h3">Where to go from here</h3>
        <a href="XHelp.dc.html">Help – documentation, tutorials, every supported device, EEP and gateway</a><a href="XSettings.dc.html">Settings – configure without writing yaml</a><a href="#">Repository and change log</a><a href="#">Report an issue</a>
        <div style="display:flex;gap:8px;margin-top:6px"><button class="btn">Copy diagnostics</button><button class="btn">Export configuration</button></div></section>
      <section class="card" style="padding:14px 16px"><h3 class="h3" style="margin-bottom:6px">Platforms</h3><div style="display:grid;grid-template-columns:1fr auto;gap:4px 12px;font-size:13px">{plats}</div></section>
      <section class="card" style="padding:14px 16px"><h3 class="h3" style="margin-bottom:6px">Dependencies</h3>
        <div class="mono" style="line-height:1.8">eltako14bus==2.0.3<br>enocean&gt;=0.60.1<br>strenum<br>pyserial-asyncio</div>
        <div class="muted" style="font-size:12px;margin-top:6px">The web UI is part of this integration – no additional package is needed.</div></section>
    </div>'''


page('XAbout.dc.html', 'about', 'About', 'Information about the Home Assistant ELTAKO integration', '', about_body(), h=1500)
