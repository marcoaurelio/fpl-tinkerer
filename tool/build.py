import json, os, sys
R = os.path.dirname(os.path.abspath(__file__))
d = open(f"{R}/data.json").read()
t = open(f"{R}/template.html").read()
open(f"{R}/fpl-tinkerer.html", 'w').write(t.replace('__DATA__', d.replace('</', '<\\/')))
print('built', len(t) + len(d))
