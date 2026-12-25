"""Lee Reporte Mapocho y escribe site/datos.json. Si algo no calza, conserva el último dato válido."""
import datetime as dt, html, json, pathlib, re, sys, urllib.request

URL = "https://www.gob.cl/reportemapocho/"
OUT = pathlib.Path(__file__).parent / "site" / "datos.json"
LIMITES = {"Manganeso": 0.2, "Cobre": 0.2, "Hierro": 5, "Aluminio": 5}  # NCh 1333, mg/L

def texto(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())

def parsear(pagina):
    pagina = re.sub(r"(?s)<!--.*?-->", "", pagina)
    canales = []
    for bloque in re.split(r"""<div class=['"]rm-canal['"]>""", pagina)[1:]:
        sub = re.search(r"""(?s)<p class=['"]rm-sub['"]>(.*?)</p>""", bloque)
        tabla = re.search(r"(?s)<table.*?</table>", bloque)
        if not (sub and tabla):
            raise ValueError("bloque de canal sin fecha o sin tabla")
        nombre, _, fecha = texto(sub[1]).partition(" · ")
        vals = []
        for fila in re.findall(r"(?s)<tr>(.*?)</tr>", tabla[0]):
            c = [texto(x) for x in re.findall(r"(?s)<td[^>]*>(.*?)</td>", fila)]
            if not c:
                continue
            metal, medido, limite = c[0], c[1], c[2]
            m = re.fullmatch(r"(Menos de )?([\d.,]+) mg/L", medido)
            lim = float(limite.split()[0].replace(",", "."))
            if metal not in LIMITES or not m or lim != LIMITES[metal]:
                raise ValueError(f"fila inesperada en {nombre}: {c}")
            vals.append([metal, float(m[2].replace(",", ".")), lim, bool(m[1])])
        if not nombre.startswith("Canal") or not fecha or len(vals) < 2:
            raise ValueError(f"canal incompleto: {nombre}")
        canales.append({"name": nombre, "date": fecha, "vals": vals})
    if not canales:
        raise ValueError("no se encontraron canales")
    estado = re.search(r"""(?s)<div class=['"]eh['"]>((?:(?!</div>).)*?bocatomas cerradas.*?)</div>(.*?)</small>""", pagina)
    if not estado:
        raise ValueError("no se encontró el estado de las bocatomas")
    corte = re.search(r"(?s)<small>(.*)", estado[2])
    return {"estado": texto(estado[1]), "estado_fuente": texto(corte[1]) if corte else "", "canales": canales}

def main():
    ahora = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    previo = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (mapa-mapocho)"})
        nuevo = parsear(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
        if previo and len(nuevo["canales"]) < len(previo["canales"]):
            raise ValueError("la página muestra menos canales que antes; revisar a mano")
        datos, codigo = {**nuevo, "revisado": ahora, "error": None}, 0
    except Exception as e:
        print("ERROR:", e, file=sys.stderr)
        if not previo:
            return 1
        datos, codigo = {**previo, "error": str(e)}, 1
    OUT.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(datos["estado"], "|", len(datos["canales"]), "canales")
    return codigo

if __name__ == "__main__":
    sys.exit(main())
