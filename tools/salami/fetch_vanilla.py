"""Salami Rust CI: lädt Minecraft 26.3 (Client, Server, Libraries, Assets) von Mojang in einen Ordner.

Nur für den Build: horizon-prepare braucht die Jars, um die Exporter zu kompilieren und zu prüfen.
Nichts davon landet in einem Release. Aufruf: python3 fetch_vanilla.py ZIELORDNER
"""
import json, os, sys, urllib.request, concurrent.futures as cf, hashlib
meta = sys.argv[1]
VERSION = "26.3"
def get(url): return urllib.request.urlopen(url, timeout=60).read()
def save(url, path, sha1=None):
    if os.path.exists(path) and (not sha1 or hashlib.sha1(open(path,'rb').read()).hexdigest()==sha1): return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url); open(path,'wb').write(data)
# Horizon accepts only the version file research-lock.json pins; Mojang may have republished it.
pin = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "research-lock.json")))["minecraft"]["manifest_sha1"]
raw = get(f"https://piston-meta.mojang.com/v1/packages/{pin}/{VERSION}.json")
assert hashlib.sha1(raw).hexdigest() == pin, "pinned version file does not match its sha1"
vj = json.loads(raw)
os.makedirs(f"{meta}/vanilla", exist_ok=True); open(f"{meta}/vanilla/{VERSION}.json","wb").write(raw)
save(vj["downloads"]["client"]["url"], f"{meta}/versions/{VERSION}/{VERSION}.jar", vj["downloads"]["client"]["sha1"])
save(vj["downloads"]["server"]["url"], f"{meta}/vanilla/server-{VERSION}.jar", vj["downloads"]["server"]["sha1"])
jobs=[]
for lib in vj["libraries"]:
    a = lib.get("downloads",{}).get("artifact")
    if a: jobs.append((a["url"], f"{meta}/libraries/{a['path']}", a["sha1"]))
ai = vj["assetIndex"]; idx = get(ai["url"])
os.makedirs(f"{meta}/assets/indexes", exist_ok=True); open(f"{meta}/assets/indexes/{ai['id']}.json","wb").write(idx)
for name,o in json.loads(idx)["objects"].items():
    h=o["hash"]; jobs.append((f"https://resources.download.minecraft.net/{h[:2]}/{h}", f"{meta}/assets/objects/{h[:2]}/{h}", h))
with cf.ThreadPoolExecutor(32) as ex: list(ex.map(lambda j: save(*j), jobs))
print("ok", len(jobs), "files; java", vj["javaVersion"])
