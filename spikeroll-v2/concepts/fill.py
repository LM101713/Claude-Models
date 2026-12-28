"""Write the measured numbers into index.html."""
import json, re, geometry as G
s = open("index.html").read()
s = re.sub(r"/\*M\*/.*?/\*E\*/", lambda _: "/*M*/" + json.dumps(json.load(open("measurements.json"))) + "/*E*/", s, flags=re.S)
s = re.sub(r"/\*S\*/.*?/\*T\*/", lambda _: "/*S*/" + json.dumps(G.spike_table()) + "/*T*/", s, flags=re.S)
open("index.html", "w").write(s)
