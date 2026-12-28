# Design

Sistema visual de la web-app (`docs/index.html`). Describe lo construido; si cambias el diseño, actualiza este archivo.

## Mundo

Catálogo tipo Vinted/Wallapop (fondo blanco, fotos de producto en pozos grises, precio en negrita, filtros en chips, pestañas subrayadas) con la ficha de un comparador tipo Idealo (una ficha por producto, "desde X €", tiendas ordenadas por precio con "Ir a la tienda"). Modo Operate: lo familiar es una virtud; la marca vive en los detalles.

## Color (Restrained)

Neutros más un único acento verde, que se usa solo para acciones (Comprar, Ir a la tienda, enlaces) y para el estado "nuevo". Los estados usan parejas fondo tintado + texto:

| Rol | Claro | Oscuro |
|---|---|---|
| Fondo `--bg` | #ffffff | #101215 |
| Pozo de foto / campo `--well` / `--chip` | #f2f3f5 | #1b1e23 / #1f2328 (las fotos usan #eceef1 en oscuro) |
| Texto / secundario / tenue | #16181d / #5d636d / #8a9099 | #eceef1 / #a1a8b2 / #7d848e |
| Líneas `--line` | #e6e8eb | #282c32 |
| Acento `--accent` | #0b7a5a (texto blanco) | #2fb487 (texto #06281c) |
| Nuevo | #e2f3ec / #0a6649 | #123a2c / #6fdcb2 |
| Bajada de precio | #fdeceb / #b42318 | #42191a / #ff9a92 |
| Bajo Cardmarket | #fff3d6 / #855000 | #3d2c0a / #ffc861 |
| Preventa | #eceef2 / #3e4550 | #262a30 / #c4cad3 |

Claro u oscuro según el ajuste del móvil (`prefers-color-scheme`).

## Tipografía

Fuente del sistema (system-ui), una sola familia. Escala fija: 12 / 13 / 14 / 15 / 17 / 19 px. Precios en 750 con `tabular-nums`. Títulos de sección 19 px, -0.015em.

## Componentes

- **Barra superior fija:** logo del 30 aniversario (`logo-30.png`, 32 px de alto, fondo transparente) + "Stock TCG", estado "Comprobado hace X min" (punto verde; ámbar si pasan más de 30 min o no hay conexión), actualizar; buscador en campo gris de 42 px; pestañas de colección subrayadas con contador (solo las que tienen algo en la pantalla actual, más la elegida) y, al final de la fila, un botón `--chip` con icono de cuadrícula y el número de colecciones que abre la hoja **Colecciones**: buscador, "Todo" y dos grupos ("Con stock ahora" / "Sin nada ahora", este plegado si son más de 6; el título del primero cambia según la pantalla), en cuadrícula de 2 columnas (3 desde 560 px): logo de 60 px sobre `--well`, nombre y contador; la actual con borde de acento y las vacías atenuadas.
- **Novedades:** filas (miniatura 64 px, evento con icono y hora, producto, colección · tienda, precio, botón Comprar). 4 visibles y "Ver todas". En escritorio, 2 columnas.
- **Logos de colección:** `docs/logos/<nombre>.webp` (320×140 máx., de tcgdex.net, wikidex.net y la sala de prensa de Pokémon), listados en `LOGOS`; el del 30 Aniversario es el de la app. Salen en la hoja Colecciones, en las pestañas (84×32 px) y sobre Novedades al abrir una colección (58 px). Sin logo: foto de un producto en la hoja y el nombre en la pestaña.
- **Herramientas:** select de orden con forma de chip, separador y chips de tipo (activo = relleno de color texto). Scroll horizontal en móvil; en ≥900 px pasan a varias líneas.
- **Fotos de producto:** el monitor prepara una miniatura de cada foto (`datos/fotos/*.jpg`, 480 px): si el fondo es claro recorta el margen sobrante, pasa el fondo a blanco puro y centra el producto con un 7 % de margen; si es una foto con fondo de color, la deja entera. La web las muestra sin relleno sobre un pozo blanco con borde de 1 px `--line` (sin borde en oscuro) y, si falta la miniatura, usa la original con un 10 % de margen.
- **Tarjeta de producto:** foto 1:1 en pozo blanco con radio 12, una sola etiqueta (prioridad Nuevo > −X % > Bajo Cardmarket > Preventa), "desde" + precio, nombre del tipo y "N tiendas · colección". Rejilla de 2/3/4/5 columnas (0/600/900/1180 px).
- **Ficha (bottom sheet `<dialog>`):** asa, cabecera con foto 88 px, nombre, colección · idioma, mejor precio; nota si agrupa varios modelos; lista de ofertas (tienda, idioma, título de la tienda en 2 líneas, etiquetas, precio con anterior tachado, "Ir a la tienda"); pie con precio medio de Cardmarket y enlace a StockTCG. En ≥720 px es un diálogo centrado de 560 px. El botón atrás de Android la cierra.
- **Navegación entre vistas (Stock, Lo mío, Calendario, Reposiciones, Ajustes):** Ajustes abre una hoja, no es una vista; barra inferior fija en el móvil (icono 23 px + texto 11,5 px, activa en color texto); en ≥900 px pasa a la cabecera como botones con fondo `--chip` en el activo.
- **Favoritos:** corazón en un círculo blanco de 36 px arriba a la derecha de la foto; activo en rojo #e5484d relleno. También en la cabecera de la ficha. Vista Favoritos: estado de los avisos prioritarios (pozo gris con botón "Activar" o línea con check), rejilla de favoritos en stock y lista "Sin stock ahora" con el último precio visto.
- **Historial de precios (ficha):** frase con el veredicto ("Es el precio más bajo de los últimos N días" en verde / "Ha estado más barato: X el día") y gráfico escalonado del mínimo diario: línea de 2 px en el acento, área al 9 %, punto final de 4 px, guías en `--line`, etiquetas máx/mín a la derecha y fechas extremas abajo; tocar o pasar el ratón muestra fecha y precio.
- **Reposiciones:** resumen en una frase (número, mediana hasta agotarse, hora y día con más movimiento), barras horizontales por tienda (8 px, pista `--well`), columnas por hora (24) y por día (7) con extremo redondeado de 4 px y valor al tocar, y lista de últimas reposiciones (producto, tienda y fecha; precio y "Se agotó en X" o "Sigue en stock" en verde).
- **Precio por sobre:** 12,5 px en `--muted` bajo el precio (tarjeta, cabecera de la ficha y cada oferta). "≈" cuando el número de sobres es el habitual del formato y no lo indica la tienda; el detalle va en el `title`. Solo ETB, bundle, booster box, mini latas, displays de mini latas o títulos que digan "N sobres/packs".
- **Acciones de oferta:** "Compartir" y "Ocultar tienda" como texto con icono de 14 px en `--muted`, bajo el título de la oferta. Compartir también como icono en la cabecera de la ficha (menú nativo de compartir; si no existe, copia el enlace).
- **Ajustes (hoja):** secciones "Tiendas ocultas" (lista con "Mostrar") y "Avisos prioritarios" (clave de GitHub), separadas por una línea.
- **Calendario (vista):** "Próximos lanzamientos" y "Recién salidos" (14 días) como filas: hoja de calendario de 52 px (mes en una franja con el acento, día en 21 px; gris si ya salió), cuenta atrás en 12,5 px (acento; rojo si falta una semana o menos; verde "Ya a la venta"), nombre en español (2 líneas), tipo, resumen de ofertas en español y foto de 64 px. Debajo, "Preventas en español" agrupadas por colección (las que salen antes, primero) con filas de tipo novedades y botón "Reservar". Las pestañas de colección se ocultan en esta vista. La ficha de un lanzamiento reutiliza la hoja: fecha larga, cuenta atrás y ofertas en español con etiqueta "Preventa" o "Disponible".
- **Lo mío (vista):** control segmentado de 46 px (pista `--chip`, opción activa en blanco con sombra suave) para "Mi colección" y "Favoritos", con contador.
- **Mi colección:** botón de texto "Añadir compra", aviso de dónde se guarda (solo móvil / falta acceso al repositorio privado), balance en un pozo gris en una frase ("Has gastado X en N productos. Hoy valen unos Y (+Z, +P %)", subida en verde y bajada en rojo, con nota de la fuente del valor) y filas tipo novedades: cantidad × producto, colección · tienda · fecha, a la derecha lo pagado, "hoy X" y la diferencia coloreada. Tocar una fila abre el formulario.
- **Formulario de compra (hoja):** producto (con sugerencias de los productos de la app, para enlazar su valor), tienda (sugerencias), precio por unidad y cantidad en dos columnas, fecha; "Añadir"/"Guardar cambios" y "Borrar" (con Deshacer). "Lo he comprado" en cada oferta de la ficha lo abre ya relleno.
- **Patrón de reposición:** en la ficha, una caja `--well` con icono de reloj: "Suele reponerse los martes por la mañana (4 de 8 veces), sobre todo en X" o "Sin un patrón claro todavía"; necesita 3 reposiciones. En favoritos sin stock aparece en la línea secundaria.
- **Presupuesto mensual (Mi colección):** caja con borde de 1 px: "Presupuesto de <mes>" + "Cambiar", barra de 8 px (acento; ámbar desde el 80 %; rojo al pasarse) y "X de Y" con "Te quedan…" / "Te has pasado…" (en rojo). Sin presupuesto, un enlace de texto para ponerlo. "Exportar a Excel" como acción de texto bajo la lista (CSV con ; y coma decimal).
- **Mis avisos (Ajustes):** lista de filtros (nombre; resumen de palabras, tipos, idioma y precio; tachado si está apagado). El formulario usa chips con casilla para tipos e idiomas (marcado = relleno color texto), dos campos en fila (precio máximo, no incluir) e interruptor de 44×26 px para activarlo.
- **Stock relámpago:** etiqueta ámbar con icono de rayo "Se agota en minutos" en las ofertas de esas tiendas, y bloque en Reposiciones con el porcentaje de reposiciones agotadas en 10 minutos o menos (mínimo 3 reposiciones y 60 %).
- **Estado del sistema (Ajustes, primera sección):** lista con icono de check verde o de información ámbar: comprobaciones de cron-job.org (ámbar si pasan más de 20 min), respaldo de GitHub (ámbar a partir de 2 h) y caducidad de la clave de cron-job.org (ámbar a 7 días o menos).
- **Amazon por invitación (Calendario, entre lanzamientos y preventas):** `details` "¿Cómo funciona?", grupo "De tus colecciones" (con cuántas faltan por pedir; ordenadas por tipo) y el resto agrupadas por colección. Filas tipo novedades con el tipo ("Display de 18 sobres" cuando toca), colección · Amazon, precio, botón "Pedir invitación" y acción de texto "Marcar pedida"/"Ya la pedí" (verde). En la ficha de un producto con campaña abierta, una caja `--well` con icono de sobre y botón "Pedir".
- **En tiendas de Madrid (Stock, entre Novedades y En stock):** solo aparece si hay alguna unidad. Una fila `details` por producto (foto, nombre, colección · cadena · "agotado online", precio y número de tiendas en acento); al abrirla, lista `--well` con dirección, enlace al mapa y unidades.
- **Aviso de respaldo:** con la misma caja `.aviso` (ámbar) que el de sin conexión: "StockTCG no se actualiza desde las HH:MM…" cuando `datos/stock.json` trae `retraso`.
- **Tooltip** (fondo color texto, 12,5 px) y **aviso flotante** encima de la barra inferior; puede llevar una acción ("Deshacer") en verde claro, y entonces dura 5 s.
- **Etiquetas:** 22 px de alto, radio 6, 12 px en 650.
- **Botones:** 34 px (42 px el grande), radio 9–10, acento sólido.
- **Iconos:** SVG propios en `<symbol>`, trazo 1.8, extremos redondeados. Sin emoji.
- **Estados:** esqueleto con latido al cargar, aviso ámbar sin conexión, vacíos que explican qué pasa (sin resultados → borrar búsqueda; sin stock → te avisaremos).

## Movimiento

Solo para indicar estado: la ficha sube en 240 ms (cubic-bezier .2,.8,.2,1), zoom de foto del 3,5 % al pasar el ratón, giro del icono de actualizar. Se desactiva con `prefers-reduced-motion`.
