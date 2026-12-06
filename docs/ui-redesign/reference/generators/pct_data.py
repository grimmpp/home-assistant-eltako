# Example data for the UI: the three PCT14 exports of the Musterhaus installation (EG, 1.OG, 2.OG).
# Mapping follows config_import.pct14_to_config of the integration.
import json as _json

_RAW = _json.load(open('/home/claude/pct/pct.json'))
FLOORS = [('EG', '24378200-Musterhaus_EG.xml'), ('1.OG', '7ca885e1-Musterhaus_1.OG.xml'), ('2.OG', '9d7049f6-Musterhaus_2.OG.xml')]
FILENAME = {'EG': 'Musterhaus_EG.xml', '1.OG': 'Musterhaus_1.OG.xml', '2.OG': 'Musterhaus_2.OG.xml'}
KF = {2: 'DIRECTION_PUSH_BUTTON_TOP_ON', 30: 'FOUR_FOLD_PUSH_BUTTON', 67: 'HUMIDITY_TEMPERATURE_SENSOR_ACCORDING_TO_EEP_A5_04_02'}
CATALOG = {'FWG14MS': ('sensor', 'A5-13-01', 'weather station'), 'FD2G14': ('light', 'A5-38-08', 'DALI group'),
           'FHK14': ('climate', 'A5-10-06', 'heating'), 'FSB14': ('cover', 'G5-3F-7F', 'shutter'), 'FSR14-2x': ('light', 'M5-38-08', 'switch')}
GATEWAY_TYPES = {'FGW14', 'FTD14'}

def le(hex8):   # PCT14 stores addresses little endian
    b = [hex8[i:i + 2] for i in range(0, 8, 2)]
    return '-'.join(reversed(b))

def addr(i):
    return '00-00-00-%02X' % i

BUSES = []
for floor, f in FLOORS:
    d = _RAW[f]
    modules, entities, senders, skipped, unknown = [], [], {}, [], []
    for dev in d['devs']:
        name, a, rng = dev['name'], dev['addr'], dev['rng']
        chans = dict(dev['chans'])
        taught = [dict(id=le(e['id']), kf=KF.get(e['f'], str(e['f'])), fn=e['f'], key=e['b'], ch=e['ch']) for e in dev['ents']]
        m = dict(key=f"{floor}-{a}", name=name, desc=dev['desc'], addr=a, rng=rng, sw=dev['sw'], taught=taught, channels=[])
        if name in GATEWAY_TYPES:
            m['gateway'] = True
            skipped.append(name)
        cat = CATALOG.get(name)
        for c in range(1, rng + 1):
            label = chans.get(str(c), '') if dev['chans'] else ''
            if name == 'FD2G14':
                ename = f"FD2G14 - {addr(a + c - 1)} ({c}/{rng})"
            else:
                parts = [p for p in (dev['desc'], label) if p]
                ename = ' - '.join([name] + parts) if parts else f"{name} - {addr(a + c - 1)}"
                if rng > 1 and not label:
                    ename += f" ({c}/{rng})"
            m['channels'].append(dict(ch=c, address=addr(a + c - 1), label=label or dev['desc'], name=ename,
                                      sender='00-00-B0-%02X' % ((a + c - 1) % 128), senders=[t for t in taught if t['ch'] in (c, 3) or rng == 1]))
            if cat:
                entities.append(dict(name=ename, address=addr(a + c - 1), platform=cat[0], eep=cat[1], module=name, pos=a + c - 1, floor=floor))
        modules.append(m)
        for t in taught:
            if t['id'].startswith('00-00-'):
                if not t['id'].startswith('00-00-B'):
                    unknown.append(dict(id=t['id'], module=f"{name} {chans.get(str(t['ch']), '') or dev['desc']}".strip(), kf=t['kf']))
                continue
            s = senders.setdefault(t['id'], dict(id=t['id'], kf=t['kf'], targets=[]))
            tgt = (dev['desc'] or ', '.join(v for k, v in dev['chans'] if v and (t['ch'] in (int(k), 3))) or name)
            s['targets'].append(f"{name} {tgt}".strip())
    sensors = [s for s in senders.values() if 'HUMIDITY' in s['kf']]
    buttons = [s for s in senders.values() if 'PUSH_BUTTON' in s['kf']]
    BUSES.append(dict(floor=floor, file=FILENAME[floor], base=d['base'], modules=modules, entities=entities,
                      sensors=sensors, buttons=buttons, skipped=skipped, unknown=unknown,
                      total=len(entities) + len(sensors) + len(buttons)))

if __name__ == '__main__':
    for b in BUSES:
        print(b['floor'], b['base'], 'entities', len(b['entities']), 'sensors', len(b['sensors']), 'buttons', len(b['buttons']), 'total', b['total'], 'skipped', b['skipped'], 'unknown', b['unknown'])
        for s in b['sensors'] + b['buttons']:
            print('   ', s['id'], s['kf'][:22], s['targets'])
