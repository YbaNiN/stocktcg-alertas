"""Stock de Toys R Us en las tiendas de Madrid, consultado desde el PC.

Toys R Us no atiende a los servidores de GitHub, así que esta parte la lanza el Programador de tareas de
Windows cada 10 minutos. Usa los mismos filtros que el monitor y avisa por el mismo canal de ntfy.
Manda el stock al monitor de GitHub por un canal privado (canal_pc.py), que lo publica en la app y avisa si el PC
deja de dar señales. Si es Toys R Us quien falla, avisa el propio PC.
Guarda su estado y su registro en estado/ (no se sube a GitHub).
"""

import hashlib
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

DIR = Path(__file__).resolve().parent
ESTADO = DIR / "estado" / "toysrus.json"
REGISTRO = DIR / "estado" / "toysrus.log"
CANAL = DIR.parent / ".ntfy_topic_stocktcg.txt"
CADENA = "Toys R Us"
OLVIDO = timedelta(hours=2)          # una tienda que tuvo stock hace menos de esto no se vuelve a avisar
LATIDO = timedelta(minutes=30)       # cada cuánto se da señal de vida aunque no cambie nada
FALLOS_SEGUIDOS = 3                  # a partir de aquí se avisa de que no se puede consultar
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


def consultar(estado, ahora):
    """Lee Toys R Us, actualiza el estado y devuelve los avisos que hay que mandar."""
    import monitor
    import tiendas_fisicas
    general, alertas, _, alertas_app = monitor.cargar_filtros(estado)
    cumple = lambda i: (a := monitor.primer_filtro(i, alertas, general)) and a.get("nombre", "sin nombre")
    huella = json.dumps(alertas, sort_keys=True, ensure_ascii=False)
    leidos = tiendas_fisicas.leer_toysrus(cumple)
    antes = estado.get("fisicas")
    despues = tiendas_fisicas.juntar(CADENA, leidos, antes, ahora.isoformat(timespec="seconds"))
    nuevas, vistos = tiendas_fisicas.novedades(antes, despues, estado.get("vistos"), ahora.timestamp(), OLVIDO.total_seconds())
    if not antes:  # primera vez: se cuenta lo que ya hay
        nuevas = [(p, p["tiendas"]) for p in despues["productos"].values() if p["tiendas"]]
    elif estado.get("filtros") != huella:
        nuevas = []  # con filtros recién cambiados, lo que ya había no es una novedad
    con_stock = sum(bool(p["tiendas"]) for p in despues["productos"].values())
    apuntar(f"{len(leidos)} productos consultados, {con_stock} con stock, {len(nuevas)} avisos")
    estado.update({"fisicas": despues, "vistos": vistos, "filtros": huella, "alertas_app": alertas_app})
    if not nuevas or not general.get("avisar_tiendas_fisicas", True):
        return []
    _, ocultas = monitor.cargar_preferencias()
    return [] if monitor.normalizar(CADENA) in ocultas else [monitor.aviso_tienda_fisica(p, t) for p, t in nuevas]


def dar_senal(estado, ahora):
    """Manda el stock al monitor si ha cambiado o si toca dar señal de vida."""
    import canal_pc
    # Solo lo leído hace menos de 2 h: si Toys R Us deja de responder, la app no enseña stock viejo como si fuera actual
    productos = [{k: v for k, v in p.items() if k != "leido"} for p in estado.get("fisicas", {}).get("productos", {}).values()
                 if p["tiendas"] and ahora - datetime.fromisoformat(p["leido"]) < OLVIDO]
    huella = hashlib.sha1(json.dumps(productos, sort_keys=True).encode()).hexdigest()
    if huella == estado.get("enviado") and ahora.timestamp() - estado.get("enviado_ts", 0) < LATIDO.total_seconds() - 60:
        return
    canal_pc.enviar(os.environ["NTFY_TOPIC"], productos)
    estado.update({"enviado": huella, "enviado_ts": ahora.timestamp()})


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
    avisos = []
    if not (estado.get("parado_hasta") and ahora < datetime.fromisoformat(estado["parado_hasta"])):
        estado.pop("parado_hasta", None)
        try:
            avisos = consultar(estado, ahora)
            if estado.pop("avisado_fallo", None):
                avisos.append({"title": "✅ Toys R Us vuelve a responder", "message": "Sigo vigilando sus tiendas de Madrid.",
                               "priority": 2, "tags": ["white_check_mark"]})
            estado["fallos"] = 0
        except Exception as e:
            estado["fallos"] = estado.get("fallos", 0) + 1
            apuntar(f"Fallo {estado['fallos']}: {type(e).__name__}: {e}")
            rechazo = getattr(e, "code", None) in tiendas_fisicas.RECHAZOS
            if rechazo:
                estado["parado_hasta"] = (ahora + ESPERA_RECHAZO).isoformat()
            if (rechazo or estado["fallos"] >= FALLOS_SEGUIDOS) and not estado.get("avisado_fallo"):
                estado["avisado_fallo"] = True
                motivo = "Su web rechaza las consultas: no insisto y vuelvo a probar cada 6 horas." if rechazo else \
                         "Llevo media hora sin poder leer su stock. Sigo intentándolo cada 10 minutos."
                avisos.append({"title": "⚠️ No puedo consultar Toys R Us", "priority": 3, "tags": ["warning"],
                               "message": f"{motivo} Tu PC funciona y el resto del monitor también."})
    # Se guarda antes de avisar: si algo falla al enviar, no se repiten los avisos en cada pasada
    guardar(estado)
    for mensaje in avisos:
        monitor.enviar_ntfy(mensaje)
    try:
        dar_senal(estado, ahora)
        guardar(estado)
    except Exception as e:
        apuntar(f"No se ha podido dar señal al monitor: {type(e).__name__}")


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
