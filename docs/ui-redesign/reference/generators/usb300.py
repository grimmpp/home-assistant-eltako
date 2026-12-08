# USB300 directly on Home Assistant + a few decentral (wireless) actuators taught in through it.
USB = dict(id=2, name='USB300 - enocean-usb300 (Id: 2)', port='/dev/ttyUSB2', proto='ESP3', base='FF-80-12-00')

# key, name, product, kind, actuator id (feedback), HA sender, floor, dBm, taught in, teach-in payload
USB_ACT = [
    ('u1', 'Terrasse', 'FSR61NP-230V', 'light', '05-12-9A-10', 'FF-80-12-01', 'EG', -64, True, 'E0 40 0D 80'),
    ('u2', 'Esstisch', 'FUD61NPN-230V', 'light', '05-1C-44-21', 'FF-80-12-02', 'EG', -71, True, 'E0 40 0D 80'),
    ('u3', 'Dachfenster', 'FSB61NP-230V', 'cover', '05-2C-11-80', 'FF-80-12-03', '2.OG', -78, True, 'FF F8 0D 80'),
    ('u4', 'Gartensteckdose', 'FSR61NP-230V', 'light', '05-12-9B-07', 'FF-80-12-04', 'EG', -86, False, 'E0 40 0D 80'),
]
EEP_OF = {'FSR61NP-230V': ('M5-38-08', 'A5-38-08'), 'FUD61NPN-230V': ('A5-38-08', 'A5-38-08'), 'FSB61NP-230V': ('G5-3F-7F', 'H5-3F-7F')}

def dbm_for(addr, floor):
    h = int(addr[-2:], 16)
    lo = {'EG': -60, '1.OG': -68, '2.OG': -80}[floor]
    return lo - (h % 9)

def crc8(b):
    c = 0
    for x in b:
        c ^= x
        for _ in range(8):
            c = ((c << 1) ^ 7) & 255 if c & 128 else (c << 1) & 255
    return c

def esp3(rorg, data, sender, status=0, dbm=0xFF):
    h = [0, 1 + len(data) + 4 + 1, 7, 1]
    d = [rorg] + data + sender + [status]
    o = [3, 0xFF, 0xFF, 0xFF, 0xFF, dbm, 0]
    return ' '.join('%02X' % x for x in [0x55] + h + [crc8(h)] + d + o + [crc8(d + o)])

def hx(s):
    return [int(x, 16) for x in s.replace('-', ' ').split()]
