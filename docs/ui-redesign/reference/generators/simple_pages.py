# simple-view pages: the same content under the simple header
SIMPLE = open(os.path.join(OUT, 'Main.dc.html')).read()
s0 = SIMPLE.index('<main ')
s1 = SIMPLE.index('</main>') + len('</main>')
OFF = 'color:#22303f;border-radius:8px;padding:9px 14px;text-decoration:none'
ACT = 'background:#e6eef8;color:#1d5aa6;border-radius:8px;padding:9px 14px;font-weight:500;text-decoration:none'
NAV_MY = f'<a href="#" style="{ACT}">My devices</a>'
NAV_HELP = f'<a href="SHelp.dc.html" style="{OFF}">Help</a>'
NAV_ABOUT = f'<a href="SAbout.dc.html" style="{OFF}">About</a>'
for fname, title, sub, body, active, expert in [
        ('SHelp.dc.html', 'Help', 'Documentation, tutorials and everything this integration supports', help_body(), 'help', 'XHelp.dc.html'),
        ('SAbout.dc.html', 'About', 'Information about the Home Assistant ELTAKO integration', about_body(), 'about', 'XAbout.dc.html')]:
    src = SIMPLE[:s0] + ('<main style="max-width:1200px;margin:0 auto;padding:28px 32px 48px;display:flex;flex-direction:column;gap:18px">\n'
                         f'    <div><h1 style="margin:0;font-size:28px;font-weight:500">{title}</h1><p class="muted" style="margin:4px 0 0;font-size:14px">{sub}</p></div>\n'
                         + body + '\n  </main>') + SIMPLE[s1:]
    for a, b in [('<title>My devices – simple view</title>', f'<title>{title} – simple view</title>'),
                 (NAV_MY, f'<a href="Main.dc.html" style="{OFF}">My devices</a>'),
                 (NAV_HELP, f'<a href="SHelp.dc.html" style="{ACT if active == "help" else OFF}">Help</a>'),
                 (NAV_ABOUT, f'<a href="SAbout.dc.html" style="{ACT if active == "about" else OFF}">About</a>'),
                 ('<a href="Expert.dc.html" class="btn" style="border:0;min-height:34px;padding:6px 14px">Expert</a>',
                  f'<a href="{expert}" class="btn" style="border:0;min-height:34px;padding:6px 14px">Expert</a>')]:
        assert a in src, (fname, a[:50])
        src = src.replace(a, b)
    with open(os.path.join(OUT, fname), 'w') as fh:
        fh.write(src)
    print(fname, len(src))
