"""Recuento de obras por Pokémon con la API oficial de rule34.xxx.

Solo pide metadatos (nombre de etiqueta, número de publicaciones y tipo de
etiqueta). No descarga ni abre ninguna imagen.

Uso:
    python recuento_api.py            # escribe recuento_api.csv junto al script

Si la API pide credenciales, crea las variables de entorno R34_USER_ID y
R34_API_KEY (se sacan gratis en rule34.xxx > My Account > Options).
"""
import csv, io, os, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

POKEAPI = "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv/pokemon_species.csv"
API = "https://api.rule34.xxx/index.php"
UA = {"User-Agent": "recuento-pokemon/1.0"}
CRED = {k: v for k, v in (("user_id", os.environ.get("R34_USER_ID")), ("api_key", os.environ.get("R34_API_KEY"))) if v}
TIPOS = {"0": "general", "1": "artist", "3": "copyright", "4": "character", "5": "metadata", "6": "ambiguous"}

def get(params):
    url = API + "?" + urllib.parse.urlencode({**params, **CRED})
    for intento in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            time.sleep(3 + 5 * intento)
    print("  (sin respuesta para", params.get("name"), "- se anota como error y sigue)", flush=True)
    return None

def etiqueta(nombre):
    """Devuelve (count, tipo) de la etiqueta exacta, o (0, '') si no existe."""
    xml = get({"page": "dapi", "s": "tag", "q": "index", "name": nombre})
    if xml is None:
        return -1, "error"
    if "missing authentication" in xml.lower() or "api key" in xml.lower():
        sys.exit("La API pide credenciales: define R34_USER_ID y R34_API_KEY.")
    try:
        for t in ET.fromstring(xml).iter("tag"):
            if t.get("name") == nombre:
                return int(t.get("count", 0)), TIPOS.get(t.get("type", ""), t.get("type", ""))
    except ET.ParseError:
        pass
    return 0, ""

def candidatas(i):
    c = [i, i.replace("-", "_"), i + "_(pokemon)", i.replace("-", "_") + "_(pokemon)", i.replace("-", "")]
    extra = {"mr-mime": ["mr._mime"], "nidoran-f": ["nidoran♀", "nidoran_(female)"], "nidoran-m": ["nidoran♂", "nidoran_(male)"],
             "farfetchd": ["farfetch'd"], "sirfetchd": ["sirfetch'd"], "flabebe": ["flabébé"], "mime-jr": ["mime_jr."],
             "mr-rime": ["mr._rime"], "type-null": ["type:_null", "type_null"], "ho-oh": ["ho-oh"], "porygon-z": ["porygon-z"]}
    c += extra.get(i, [])
    vistas = []
    for x in c:
        if x not in vistas:
            vistas.append(x)
    return vistas

def main():
    especies = list(csv.DictReader(io.StringIO(urllib.request.urlopen(urllib.request.Request(POKEAPI, headers=UA)).read().decode())))
    especies = [e for e in especies if int(e["id"]) <= 1025]
    salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recuento_api.csv")
    hechas = {}
    if os.path.exists(salida):  # permite reanudar
        for r in csv.DictReader(open(salida, encoding="utf-8")):
            hechas[r["id"]] = r
    with open(salida, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if not hechas:
            w.writerow(["id", "especie", "etiqueta", "obras", "tipo", "todas"])
        for n, e in enumerate(especies, 1):
            if e["id"] in hechas:
                continue
            res = []
            for cand in candidatas(e["identifier"]):
                cnt, tipo = etiqueta(cand)
                if cnt > 0:
                    res.append((cnt, cand, tipo))
                elif cnt < 0:
                    res.append((0, cand, "error"))
                time.sleep(0.35)
            res.sort(reverse=True)
            mejor = res[0] if res else (0, "", "")
            w.writerow([e["id"], e["identifier"], mejor[1], mejor[0], mejor[2], ";".join(f"{c}:{k}:{t}" for k, c, t in res)])
            fh.flush()
            if n % 50 == 0:
                print(f"{n}/{len(especies)}", flush=True)
    print("Hecho:", salida)

if __name__ == "__main__":
    main()
