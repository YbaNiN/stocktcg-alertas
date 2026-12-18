# StockTCG alertas

Avisos en el móvil cuando vuelve a haber stock en [stocktcg.net](https://stocktcg.net) de los
productos que te interesan.

cron-job.org lanza `monitor.py` en GitHub Actions cada 5 minutos (y GitHub lo ejecuta cada 30 como respaldo). El script descarga el catálogo de StockTCG,
aplica tus filtros de `filtros.toml` y, si un producto que cumple algún filtro vuelve a estar
disponible, manda una notificación al móvil a través de [ntfy](https://ntfy.sh).

📱 **Web-app: https://ybanin.github.io/stocktcg-alertas/**. Todo lo que hay en stock ahora mismo
según tus filtros, con fotos, precios y enlace directo a cada tienda. En Chrome para Android:
menú ⋮ → **Instalar aplicación** (o **Añadir a pantalla de inicio**) y se abre como una app.
La web está en `docs/` y los datos que muestra en `datos/stock.json`, que se actualizan solos.

## Cambiar lo que te avisa

Desde la app: **Ajustes → Mis avisos** (necesita la clave de GitHub de la app). Se guardan en
`stocktcg-favoritos/filtros.json` y se aplican en la siguiente comprobación. Las opciones generales
(idioma por defecto, bajadas, chollos, preventas en español) siguen en [`filtros.toml`](filtros.toml).

## Pedir un resumen del stock actual

Pestaña **Actions** → **Vigilar stock** → **Run workflow** → **Run workflow**.
Te llega una notificación por cada filtro con todo lo que hay en stock ahora mismo.
También llega automáticamente cada vez que cambias `filtros.toml`.

## Pausar los avisos

Pestaña **Actions** → **Vigilar stock** → menú `···` → **Disable workflow** (y **Enable** para volver).

## Notas

- Solo avisa de **reposiciones**: productos que no estaban disponibles en la comprobación anterior.
  Lo que ya estaba en stock lo tienes en el resumen y en la web-app.
- Si el repositorio pasa 60 días sin cambios, GitHub pausa las ejecuciones programadas y te avisa
  por email. Basta con volver a activarlo en Actions.
- Los precios en otras monedas (DKK, SEK, CHF…) se convierten a euros de forma aproximada.
- **Si StockTCG se atasca** (su catálogo lleva más de 30 min sin actualizarse), el monitor entra en
  modo respaldo: lee directamente en cada tienda los productos de tus colecciones (datos de Shopify o
  schema.org de la propia página) y sigue avisando de las reposiciones. Lo que no se deja leer se
  completa con el feed de reposiciones de StockTCG, si avanza. No detecta productos nuevos. Te avisa
  al entrar y al salir de este modo, y la app muestra un aviso mientras dure.
- **Segunda fuente: stocktcg.es** (otra web, independiente de stocktcg.net). Cada 3 horas se leen, despacio,
  las que interesan de sus páginas de comparador de Pokémon en español: añade las ofertas de tiendas que stocktcg.net no
  vigila (se reconocen por el dominio) en la misma ficha del producto, y con StockTCG atascado también
  sirve para saber qué se ha repuesto en las tiendas que no se dejan leer. Si falla, se
  mantiene lo anterior un máximo de 8 horas; si nos rechaza, no se insiste en 12 horas.
- **Tiendas físicas de Madrid** (`tiendas_fisicas.py`): cada 10 minutos consulta el stock por tienda de Toy Planet de los productos que cumplen tus filtros y avisa cuando entran unidades. Se desactiva con `avisar_tiendas_fisicas = false` en `[general]`.
- **Toys R Us** (`toysrus_local.py`): igual, pero desde el PC, porque no atiende a los servidores de GitHub. La lanza cada 10 minutos la tarea de Windows "Stock TCG - Toys R Us"; registro en `estado/toysrus.log`. El PC manda el stock al monitor por un canal privado de ntfy (`canal_pc.py`) para que salga en la app; el monitor avisa si pasa 2 horas sin noticias (de 10 a 22 h) y el PC avisa si Toys R Us no responde.
