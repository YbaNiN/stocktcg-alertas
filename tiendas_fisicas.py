"""Stock en las tiendas físicas de Madrid de las cadenas que lo publican. Ahora: Toy Planet.

Solo se consultan los productos que cumplen algún filtro. El programa se identifica como lo que es y
va despacio; si una cadena no responde, se conserva lo último leído (así no hay falsos avisos).
"""

import html
import http.cookiejar
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

USER_AGENT = "stocktcg-alertas/1.0 (monitor personal; github.com/YbaNiN)"
PAUSA = 0.5            # segundos entre consultas a la misma cadena
ESPERA = 15            # segundos máximos por consulta
LIMITE_CADENA = 75     # segundos máximos por cadena en cada lectura

RECHAZOS = {401, 403, 429, 451}   # la web rechaza la consulta

TOYPLANET = "https://www.toyplanet.com"
TOYPLANET_STOCK = "https://toyplanet.lineagrafica.es/api"
TOYSRUS = "https://www.toysrus.es"
TOYSRUS_CARTAS = TOYSRUS + "/Cartas-Pokemon/c/cartas-pokemon"


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", texto.lower()).strip()


def tipo_de(titulo):
    """(fmt, fmtName) como los de StockTCG, deducidos del nombre que le da la juguetería."""
    t = normalizar(titulo)
    palabras = set(t.split())
    if "ultra premium" in t:
        return "ultra-premium-collection", "Ultra Premium Collection"
    if "etb" in palabras or "elite trainer" in t or ("caja" in palabras and "entrenador" in palabras):
        return "etb", "ETB"
    if "booster bundle" in t or re.search(r"\blote (de )?(\d+ )?sobres", t):
        return "booster-bundle", "Booster Bundle"
    if "booster box" in t or re.search(r"\b(caja|display)( de)? (18|36) sobres", t):
        return "booster-box", "Booster Box / Display"
    if "blister" in t or re.search(r"\bpack (de )?3 sobres", t):
        return "blister", "Blister"
    if "mini lata" in t or "mini tin" in t:
        return "mini-tin", "Mini Tin"
    if palabras & {"lata", "latas", "tin", "tins"}:
        return "tin", "Tin"
    if palabras & {"baraja", "deck"}:
        return "deck", "Deck"
    if "premium" in palabras:
        return "premium-collection", "Premium Collection"
    if palabras & {"coleccion", "collection", "album", "poster", "caja", "box"}:
        return "collection-box", "Collection Box"
    if palabras & {"sobre", "sobres", "booster"}:
        return "booster-pack", "Sobre / Pack"
    return "otros", "Otros"


def como_item(cadena, ref, titulo, url, precio, img, online):
    """Producto con la forma de los de StockTCG, para poder pasarle los mismos filtros."""
    t = normalizar(titulo)
    palabras = set(t.split())
    fmt, fmt_nombre = tipo_de(titulo)
    coleccion = ""
    if "aniversario" in t and re.search(r"\b30", t) and "dia de pokemon" not in t:
        coleccion = "30th Celebration / Celebración 30 Aniversario"
    elif "rivales destinados" in t:
        coleccion = "Destined Rivals / Rivales Predestinados"
    idioma = "en" if palabras & {"en", "ingles", "english"} and "en espanol" not in t else \
             "ja" if palabras & {"japones", "japonesa"} else "es"
    if fmt == "etb" and idioma == "en":
        fmt_nombre = "ETB (inglés)"
    return {"title": titulo, "setName": coleccion, "fmt": fmt, "fmtName": fmt_nombre, "langs": idioma, "store": cadena,
            "url": url, "price": precio, "currency": "EUR", "available": True, "preorder": False, "img": img,
            "ref": ref, "online": online}


def limpiar(texto):
    return re.sub(r"\s+", " ", html.unescape(texto or "")).strip()


def nombre(titulo):
    return re.sub(r"\s*[,·-]?\s*\+\s?\d+ años$", "", limpiar(titulo))


class Cliente:
    def __init__(self):
        self.abridor = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.abridor.addheaders = [("User-Agent", USER_AGENT), ("Accept-Language", "es-ES,es;q=0.9")]
        self.fin = time.monotonic() + LIMITE_CADENA

    def pedir(self, url, datos=None):
        if time.monotonic() > self.fin:
            raise TimeoutError("se ha pasado el tiempo máximo de la cadena")
        cuerpo = urllib.parse.urlencode(datos).encode() if datos else None
        cabeceras = {"X-Requested-With": "XMLHttpRequest"} if datos else {}
        with self.abridor.open(urllib.request.Request(url, data=cuerpo, headers=cabeceras), timeout=ESPERA) as r:
            texto = r.read(5_000_000).decode("utf-8", "replace")
        time.sleep(PAUSA)
        return texto

    def json(self, url):
        return json.loads(self.pedir(url))


def lugar(texto):
    """'C.C. EL RESTON' -> 'C.C. El Reston'"""
    texto = re.sub(r"^(.{6,}?) $", r"", limpiar(texto))  # alguna dirección viene repetida
    if not texto.isupper():
        return texto
    palabras = [p if "." in p else p.capitalize() for p in texto.split()]
    return " ".join(p.lower() if i and p.lower() in {"de", "del", "la", "el", "los", "las"} else p
                    for i, p in enumerate(palabras))


def comprobar_lectura(leidos, buscados):
    """Que falle algún producto es normal; que fallen todos (o casi) es que la cadena no responde."""
    if len(leidos) * 2 < len(buscados):
        raise RuntimeError(f"solo se han podido leer {len(leidos)} de {len(buscados)} productos")


def leer_toyplanet(cumple):
    web = Cliente()
    tiendas = {}
    detalle = web.json(f"{TOYPLANET_STOCK}/store/locations/madrid")
    for t in detalle["ConsultarDetalleTiendasResponse"]["Results"]["DetalleTiendas"]["DetalleDeTiendas"]:
        if "ALM" in t["NombreLocal"].split("-")[0].split():  # nave de almacén, no es una tienda
            continue
        tiendas[t["IdTienda"]] = {"id": str(t["IdTienda"]), "nombre": "Toy Planet " + lugar(t["Localidad"]),
                                  "direccion": lugar(t["Direccion"]), "cp": limpiar(t["CodPos"])}
    if not tiendas:
        raise RuntimeError("no hay tiendas en la respuesta")

    items = []
    for pagina in range(1, 6):
        productos = web.json(f"{TOYPLANET}/collections/pokemon/products.json?limit=250&page={pagina}")["products"]
        for p in productos:
            v = p["variants"][0]
            items.append(como_item("Toy Planet", v["sku"], nombre(p["title"]),
                                   f"{TOYPLANET}/products/{urllib.parse.quote(p['handle'])}", float(v["price"]),
                                   (p.get("images") or [{}])[0].get("src"), bool(v["available"])))
        if len(productos) < 250:
            break

    leidos, buscados = [], [(i, f) for i in items if i["ref"] and (f := cumple(i))]
    for item, filtro in buscados:
        try:
            r = web.json(f"{TOYPLANET_STOCK}/inventory/get/{urllib.parse.quote(item['ref'])}/madrid")
            detalle = r["data"]["ConsultarExistenciasReferenciaResponse"]["Results"]["DetalleExistencias"]
            stock = {e["IdTienda"]: int(e["Existencias"]) for e in detalle["ExistenciasDeTiendas"]}
            if not stock:
                raise ValueError("respuesta sin tiendas")
        except Exception as e:
            print(f"  (Toy Planet, {item['title'][:50]}: {e})")
            continue
        leidos.append((item, filtro, [{**tiendas[i], "uds": n} for i, n in stock.items() if i in tiendas and n > 0]))
    comprobar_lectura(leidos, buscados)
    return leidos


def leer_toysrus(cumple):
    web = Cliente()
    pagina = web.pedir(TOYSRUS_CARTAS)
    trozos = re.split(r'<div class="product-item ', pagina)[1:]
    if not trozos:
        raise RuntimeError("la página de cartas no tiene el formato esperado")
    items = {}
    for t in trozos:
        enlace = re.search(r'href="(/[^"]*/p/(K\d+))"', t)
        titulo = re.search(r'itemprop="name"[^>]*>([^<]*)<', t)
        precio = re.search(r"js-variant-grid-price[^>]*>\s*([\d.,]+)", t)
        foto = re.search(r'itemprop="image"[^>]*src="([^"]+)"', t)
        if enlace and titulo and precio:
            items[enlace[2]] = como_item("Toys R Us", enlace[2], nombre(titulo[1]), TOYSRUS + enlace[1],
                                         float(precio[1].replace(".", "").replace(",", ".")),
                                         TOYSRUS + html.unescape(foto[1]) if foto else None,
                                         t.startswith("birch-product-inStock"))
    ficha = re.search(r'name="CSRFToken"\s+value="([^"]+)"', pagina)
    if not items or not ficha:
        raise RuntimeError("la página de cartas no tiene el formato esperado")

    leidos, buscados = [], [(i, f) for i in items.values() if (f := cumple(i))]
    for item, filtro in buscados:
        try:
            # El mismo formulario de "Consultar tiendas" de la web: devuelve las más cercanas al centro de Madrid
            r = json.loads(web.pedir(f"{TOYSRUS}/store-pickup/{item['ref']}/pointOfServices",
                                     {"locationQuery": "Madrid", "cartPage": "false", "latitude": "40.4168",
                                      "longitude": "-3.7038", "CSRFToken": ficha[1]}), strict=False)
            cerca = [t for t in r["data"] if t["postalCode"].strip().startswith("28")]
            if not cerca:
                raise ValueError("respuesta sin tiendas de Madrid")
        except Exception as e:
            if getattr(e, "code", None) in RECHAZOS:
                raise  # la web no quiere que se le consulte: no se insiste con el resto
            print(f"  (Toys R Us, {item['title'][:50]}: {e})")
            continue
        leidos.append((item, filtro, [
            {"id": t["name"], "nombre": "Toys R Us " + lugar(t["town"]), "direccion": limpiar(t["line1"]),
             "cp": t["postalCode"].strip(), "uds": int(t["stockLevel"] or 0)} for t in cerca if int(t["stockLevel"] or 0) > 0]))
    comprobar_lectura(leidos, buscados)
    return leidos


# Toys R Us no atiende a los servidores de GitHub (error 451), así que no se consulta desde aquí.
# La lanza toysrus_local.py desde el PC.
CADENAS = {"Toy Planet": leer_toyplanet}


def juntar(cadena, leidos, anterior, ahora):
    """Convierte lo leído de una cadena en {"cadenas": {cadena: hora}, "productos": {clave: producto}}. Un producto
    que no se ha podido leer esta vez conserva lo último que se supo (hasta un día)."""
    productos = {}
    for item, filtro, tiendas in leidos:
        productos[f"{cadena}|{item['ref']}"] = {
            "cadena": cadena, "ref": item["ref"], "filtro": filtro, "titulo": item["title"], "tipo": item["fmt"],
            "tipoNombre": item["fmtName"], "precio": item["price"], "url": item["url"], "img": item["img"],
            "online": item["online"], "leido": ahora, "tiendas": sorted(tiendas, key=lambda t: (t["cp"], t["id"]))}
    for k, p in ((anterior or {}).get("productos") or {}).items():
        if p["cadena"] == cadena and k not in productos \
                and datetime.fromisoformat(ahora) - datetime.fromisoformat(p["leido"]) < timedelta(days=1):
            productos[k] = p
    return {"cadenas": {cadena: ahora}, "productos": productos}


def leer(cumple, anterior, ahora):
    """Lee todas las cadenas. cumple(item) -> nombre del filtro o None.
    Devuelve {"cadenas": {nombre: hora de la última lectura buena}, "productos": {clave: producto}}."""
    viejo = anterior or {}
    cadenas, productos = dict(viejo.get("cadenas") or {}), {}
    for cadena, funcion in CADENAS.items():
        try:
            leidos = funcion(cumple)
        except Exception as e:
            print(f"  ({cadena}: no se ha podido leer el stock de sus tiendas: {e})")
            productos.update({k: p for k, p in (viejo.get("productos") or {}).items() if p["cadena"] == cadena})
            continue
        parte = juntar(cadena, leidos, viejo, ahora)
        cadenas.update(parte["cadenas"])
        productos.update(parte["productos"])
        con_stock = sum(bool(p["tiendas"]) for p in parte["productos"].values())
        print(f"{cadena} (tiendas de Madrid): {len(leidos)} productos consultados, {con_stock} con stock en alguna tienda.")
    return {"cadenas": cadenas, "productos": productos}


def novedades(antes, despues, vistos, ahora_ts, olvido):
    """[(producto, tiendas donde acaba de aparecer)] y la memoria actualizada {producto|tienda: última vez con stock}.
    Una tienda que tuvo stock hace menos de `olvido` segundos no cuenta como nueva: puede ser una unidad que va
    y viene o un cero momentáneo de la cadena. La primera lectura de una cadena es solo el punto de partida."""
    vistos = dict(vistos or {})
    nuevas = []
    for k, p in despues["productos"].items():
        if p["leido"] != despues["cadenas"].get(p["cadena"]):
            continue  # dato antiguo: no dice nada de ahora
        estreno = p["cadena"] not in (antes or {}).get("cadenas", {})
        habia = {t["id"] for t in (antes or {}).get("productos", {}).get(k, {}).get("tiendas", [])}
        tiendas = [t for t in p["tiendas"] if t["id"] not in habia and ahora_ts - vistos.get(f"{k}|{t['id']}", 0) > olvido]
        vistos.update({f"{k}|{t['id']}": ahora_ts for t in p["tiendas"]})
        if tiendas and not estreno:
            nuevas.append((p, tiendas))
    return nuevas, {k: t for k, t in vistos.items() if ahora_ts - t < 30 * 86400}
