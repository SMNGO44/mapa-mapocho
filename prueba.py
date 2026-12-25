import actualizar as a, urllib.request
p = urllib.request.urlopen(urllib.request.Request(a.URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode()
d = a.parsear(p)
for c in d["canales"]:
    print(c["name"], c["date"], [(v[0], v[1]) for v in c["vals"]])
print(d["estado"], "|", d["estado_fuente"])
for roto in ("<html></html>", p.replace("0,20 mg/L", "0,30 mg/L"), p.replace("mg/L", "ug/L")):
    try:
        a.parsear(roto); raise SystemExit("FALLO: aceptó una página alterada")
    except ValueError as e:
        print("rechazada ok:", e)
