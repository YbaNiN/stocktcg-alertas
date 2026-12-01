"""Canal privado entre el PC (toysrus_local.py) y el monitor de GitHub, a través de ntfy.

El PC manda el stock de Toys R Us y, de paso, señal de vida. El tema se deriva del tema secreto de los avisos,
así que nadie más lo conoce y el móvil no recibe estos mensajes. No se usa el repositorio porque es público:
el historial mostraría a qué horas está encendido el PC. Por lo mismo, aquí no se imprime ninguna hora.
"""

import base64
import gzip
import hashlib
import json
import os
import urllib.request

USER_AGENT = "stocktcg-alertas/1.0 (monitor personal; github.com/YbaNiN)"
MAXIMO = 3900  # ntfy admite 4096 bytes por mensaje
TIENDA = {"id": str, "nombre": str, "direccion": str, "cp": str, "uds": int}
PRODUCTO = {"cadena": str, "ref": str, "filtro": str, "titulo": str, "tipo": str, "tipoNombre": str, "url": str,
            "precio": (int, float), "online": bool}


def direccion(topic):
    servidor = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    return servidor, "pc-" + hashlib.sha256(f"stocktcg-pc:{topic}".encode()).hexdigest()[:40]


def empaquetar(productos):
    for quitar in ((), ("img",)):
        datos = [{k: v for k, v in p.items() if k not in quitar} for p in productos]
        texto = base64.b64encode(gzip.compress(json.dumps(datos, ensure_ascii=False).encode())).decode()
        if len(texto) <= MAXIMO:
            return texto
    raise ValueError("demasiados productos para un mensaje")


def producto_valido(p, cadena, web):
    """Copia limpia del producto, o None si no tiene la forma esperada (lo publica la app: no se acepta cualquier cosa)."""
    if not isinstance(p, dict) or any(not isinstance(p.get(k), t) for k, t in PRODUCTO.items()):
        return None
    if p["cadena"] != cadena or not p["url"].startswith(web + "/") or not isinstance(p.get("tiendas"), list):
        return None
    tiendas = [{k: t[k] for k in TIENDA} for t in p["tiendas"]
               if isinstance(t, dict) and all(isinstance(t.get(k), c) for k, c in TIENDA.items())]
    img = p.get("img")
    return {**{k: p[k] for k in PRODUCTO}, "tiendas": tiendas,
            "img": img if isinstance(img, str) and img.startswith(web + "/") else None}


def enviar(topic, productos):
    servidor, canal = direccion(topic)
    cuerpo = json.dumps({"topic": canal, "message": empaquetar(productos), "priority": 1}).encode()
    req = urllib.request.Request(servidor, data=cuerpo, method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    urllib.request.urlopen(req, timeout=20).read()


def recibir(topic, cadena, web, desde="3h"):
    """(hora unix, productos) del último mensaje válido del PC, o None si no hay ninguno."""
    servidor, canal = direccion(topic)
    req = urllib.request.Request(f"{servidor}/{canal}/json?poll=1&since={desde}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as r:
        lineas = r.read(2_000_000).decode("utf-8", "replace").splitlines()
    for linea in reversed(lineas):
        try:
            m = json.loads(linea)
            if m.get("event") != "message":
                continue
            lista = json.loads(gzip.decompress(base64.b64decode(m["message"])))
            return int(m["time"]), [v for p in lista if (v := producto_valido(p, cadena, web))]
        except (ValueError, KeyError, TypeError, OSError, EOFError):
            continue
    return None
