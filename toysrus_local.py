"""Stock de Toys R Us en las tiendas de Madrid, consultado desde el PC.

Toys R Us no atiende a los servidores de GitHub, así que esta parte la lanza el Programador de tareas de
Windows cada 10 minutos. Usa los mismos filtros que el monitor y avisa por el mismo canal de ntfy.
Guarda su estado y su registro en estado/ (no se sube a GitHub).
"""

import json
import os
import sys
import urllib.error
from datetime import datetime, timedelta
from pathlib import Path

DIR = Path(__file__).resolve().parent
ESTADO = DIR / "estado" / "toysrus.json"
REGISTRO = DIR / "estado" / "toysrus.log"
CANAL = DIR.parent / ".ntfy_topic_stocktcg.txt"
CADENA = "Toys R Us"
OLVIDO = timedelta(hours=2)          # una tienda que tuvo stock hace menos de esto no se vuelve a avisar
ESPERA_RECHAZO = timedelta(hours=6)  # si la web rechaza la consulta, no se insiste hasta pasado este tiempo


def apuntar(texto):
    REGISTRO.parent.mkdir(exist_ok=True)
    lineas = REGISTRO.read_text(encoding="utf-8").splitlines()[-499:] if REGISTRO.exists() else []
    lineas.append(f"{datetime.now():%Y-%m-%d %H:%M:%S} {texto}")
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def guardar(estado):
    ESTADO.parent.mkdir(exist_ok=True)
    temporal = ESTADO.with_suffix(".tmp")
    temporal.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    temporal.replace(ESTADO)


def main():
    if not os.environ.get("NTFY_TOPIC") and CANAL.exists():
        os.environ["NTFY_TOPIC"] = CANAL.read_text(encoding="utf-8").strip()
    os.environ.setdefault("GITHUB_REPOSITORY", "YbaNiN/stocktcg-alertas")
    import monitor
    import tiendas_fisicas

    try:
        estado = json.loads(ESTADO.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        estado = {}
    ahora = datetime.now(monitor.MADRID)
    if estado.get("parado_hasta") and ahora < datetime.fromisoformat(estado["parado_hasta"]):
        return

    general, alertas, _, alertas_app = monitor.cargar_filtros(estado)
    cumple = lambda i: (a := monitor.primer_filtro(i, alertas, general)) and a.get("nombre", "sin nombre")
    huella = json.dumps(alertas, sort_keys=True, ensure_ascii=False)
    hora = ahora.isoformat(timespec="seconds")
    try:
        leidos = tiendas_fisicas.leer_toysrus(cumple)
    except urllib.error.HTTPError as e:
        if e.code in tiendas_fisicas.RECHAZOS:
            estado["parado_hasta"] = (ahora + ESPERA_RECHAZO).isoformat()
            guardar(estado)
        apuntar(f"Error {e.code} de la web")
        return
    despues = tiendas_fisicas.juntar(CADENA, leidos, estado.get("fisicas"), hora)
    antes = estado.get("fisicas")
    nuevas, vistos = tiendas_fisicas.novedades(antes, despues, estado.get("vistos"), ahora.timestamp(), OLVIDO.total_seconds())
    if not antes:  # primera vez: se cuenta lo que ya hay
        nuevas = [(p, p["tiendas"]) for p in despues["productos"].values() if p["tiendas"]]
    elif estado.get("filtros") != huella:
        nuevas = []  # con filtros recién cambiados, lo que ya había no es una novedad
    con_stock = sum(bool(p["tiendas"]) for p in despues["productos"].values())
    apuntar(f"{len(leidos)} productos consultados, {con_stock} con stock, {len(nuevas)} avisos")
    # Se guarda antes de avisar: si algo falla al enviar, no se repiten los avisos en cada pasada
    guardar({"fisicas": despues, "vistos": vistos, "filtros": huella, "alertas_app": alertas_app})
    if nuevas and general.get("avisar_tiendas_fisicas", True):
        _, ocultas = monitor.cargar_preferencias()
        if monitor.normalizar(CADENA) not in ocultas:
            for p, tiendas in nuevas:
                mensaje = monitor.aviso_tienda_fisica(p, tiendas)
                mensaje["click"] = p["url"]  # Toys R Us no sale en la sección de la app
                mensaje["actions"] = mensaje["actions"][:1]
                monitor.enviar_ntfy(mensaje)


if __name__ == "__main__":
    sys.path.insert(0, str(DIR))
    os.chdir(DIR)
    if sys.stdout is None:  # con pythonw no hay consola
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    try:
        main()
    except Exception as e:
        apuntar(f"Fallo: {type(e).__name__}: {e}")
        raise SystemExit(1)
