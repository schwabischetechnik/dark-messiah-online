# Zeichenketten per Regex suchen und die Funktionen zeigen, die sie verwenden.
# Aufruf: python3 -I werkzeuge/ghidra-strings.py <engine.dll|server.dll> "<regex>"
import json, sys, urllib.parse, urllib.request
U = "http://127.0.0.1:8089"
def get(path, **q):
    with urllib.request.urlopen(U + path + "?" + urllib.parse.urlencode(q), timeout=120) as r:
        return r.read().decode()
prog, pattern = sys.argv[1], sys.argv[2]
res = json.loads(get("/search_strings", search_term=pattern, limit=300, program=prog))
for m in res["matches"]:
    if len(m["value"]) > 160:
        continue
    refs = get("/get_xrefs_to", address="0x" + m["address"], limit=8, program=prog).strip()
    funcs = []
    for line in refs.splitlines():
        if line.startswith("From "):
            a = line.split()[1]
            f = get("/get_function_by_address", address="0x" + a, program=prog).splitlines()[0]
            funcs.append(a + ":" + (f.split()[1] if f.startswith("Function:") else "?"))
    print(m["address"], repr(m["value"])[:110], "<-", ", ".join(funcs) or "-")
