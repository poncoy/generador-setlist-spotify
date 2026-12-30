# Changelog

## 3.12.5

- Velocidad: 52 canciones en 3 min 49 s (antes, 13 min 30 s). Chrome abría una ventana angosta en la que Spotify oculta las reproducciones, y cada canción esperaba 12 s de más.
- Si falla una canción (por ejemplo, por un corte de red), el proceso continúa y el CSV se guarda.
- La API key de GetSongBPM ya no aparece en los mensajes de error.
- Setlist: avisa de todas las líneas que omite, no solo de las primeras.
- `--playlists` respeta las columnas Versión y Spotify al volver a buscar canciones.
- Búsqueda: "Alive" ya no se confunde con "live" (se comparan palabras completas).
- GetSongBPM: ya no usa el BPM de otro artista.
- Reproducciones: ya no se pueden confundir con los oyentes mensuales.
- Caché: guarda el BPM de GetSongBPM y vuelve a pedir el género si quedó "Desconocido".
- Seguridad: Chrome conserva sus protecciones y la app ya no pide permisos de email ni perfil de Spotify.
- Reporte y CSV separados de `main()`, sin código repetido, y 21 pruebas nuevas.

## 3.12.4

- Pruebas automáticas (`tests/`).
- Mensajes en español neutro y correcciones de documentación.

## 3.12.3

- Creación de playlists: conexión nueva tras el scraping y reintentos ante timeouts, sin duplicar playlists.
- Búsqueda: ignora acentos, puntuación y espacios invisibles (no encontraba "Entre dos tierras" por `Héroes`/`Heroes`).
- Nueva opción `--playlists`: crea la(s) playlist(s) desde el último CSV, sin repetir el scraping.

## v3.12.2
- Bug: los órdenes con decimales (`1.1`, `5.2`, `9.3`) se trataban como `AUX` y
  esas canciones terminaban al final de la playlist. Ahora se respeta
  1 < 1.1 < 1.2 < 2 < AUX. La playlist única también se ordena por la columna Orden.

## v3.12.1
- El reporte final ahora lista **cuáles** canciones no se encontraron en Spotify
  y cuáles se encontraron pero sin número de reproducciones (con bloque, orden,
  título y artista), en vez de solo mostrar el conteo.

## v3.12.0
- `python3 -m spotify_playlist_builder --check`: autotest de ~30s que verifica
  credenciales, API de Spotify, scraper de reproducciones (con un tema real) y
  GetSongBPM. Pensado para correrlo antes de cada evento.
- Si menos de la mitad de las canciones encontradas trae reproducciones, el
  reporte final imprime un aviso grande: el scraper probablemente se rompió
  porque Spotify cambió su HTML (antes quedaba solo como columna vacía).
- Dependencias con tope de versión mayor en `requirements.txt` y nuevo
  `requirements.lock` con las versiones exactas probadas.

## v3.11.0
- Columna opcional `Spotify` en `canciones.txt` (7ma columna): pegando una
  URL/URI/ID de Spotify ahí, `buscar_track` usa ese track exacto y saltea
  la búsqueda por completo — necesario para casos que ninguna heurística de
  texto puede resolver, como "El Tiempo" de Afrodisiaco (Spotify tiene 6
  copias idénticas del mismo título/artista con IDs distintos, sin ninguna
  señal textual para elegir la correcta) o cuando la búsqueda normal se
  equivoca de forma persistente. Un pin ignora y sobrescribe cualquier
  entrada incorrecta que hubiera quedado guardada en
  `.cache_canciones.json` de una corrida anterior.
- Investigado "Tu Cárcel" (Enanitos Verdes): confirmado que las 38 coincidencias
  que devuelve Spotify para ese título son todas "En Vivo" — no existe una
  versión de estudio en su catálogo bajo ese nombre. No es un bug de matching.

## v3.10.1
- Bug real: la creación de playlist fallaba con "Read timed out (read
  timeout=5)" — spotipy usa 5 segundos de timeout por defecto, insuficiente
  para crear una playlist con varias decenas de canciones. Subido a 20s en
  ambos clientes (búsqueda y usuario).
- El aviso de última actualización del setlist (vacío/pocas canciones) ahora
  también se repite en el reporte final, no solo al arrancar — en un
  setlist largo se perdía entre el resto de la salida.
- El error de creación de playlist ahora aclara que el CSV con todos los
  datos ya se guardó antes de ese paso, para que quede claro que no se
  perdió el trabajo si falla solo la playlist.

## v3.10.0
- Caché persistente de canciones (`.cache_canciones.json`): los datos que no
  cambian entre corridas (ID de Spotify, duración, género, tonalidad, BPM,
  año, etc.) se guardan la primera vez y se reusan en setlists futuros que
  repitan el mismo tema, sin volver a pegarle a Spotify/GetSongBPM. La
  Popularidad se sigue pidiendo fresca siempre (cambia con el tiempo), igual
  que las Reproducciones (que además no pasan por este caché en absoluto,
  siguen viniendo del scraping de Selenium en cada corrida).
- Circuit-breaker para `audio-features`: si la primera llamada da 403 (app
  sin Extended Quota Mode), no se vuelve a intentar en el resto de la
  corrida — antes se reintentaba, y fallaba, en cada canción.
- El scraper de reproducciones por página individual cambió el `sleep` fijo
  de 8-11s por canción por una espera activa que sondea cada 0.5s hasta
  encontrar el dato (tope de 12s) — una página que carga en 2s ya no pierde
  los otros 6-9s esperando porque sí.

## v3.9.0
- Campo opcional `Versión` en `canciones.txt` (6ta columna, después de País):
  si vale `Vivo`, fuerza que la búsqueda traiga la versión en vivo del tema
  en vez de la de estudio. Vacío (el caso normal) sigue detectando la
  versión automáticamente del propio título, como antes.
- Ampliadas las palabras clave de "vivo" con "gira"/"tour" — sin esto, temas
  como "... Me Verás Volver Gira 2007" (la gira de reunión de Soda Stereo)
  no se detectaban como en vivo ni con el override explícito, porque el
  título no dice literalmente "vivo"/"concierto".
- Revisado el setlist real (`setlists/canciones.txt`) y marcadas explícitamente
  las 7 canciones en vivo (Queen "Live at Wembley", los 2 temas de "El Último
  Concierto" y los 4 de "Me Verás Volver Gira 2007" de Soda Stereo);
  el resto queda en estudio (incluye las 3 "Remasterizado 2007", que son
  estudio, no vivo).
- Al arrancar, avisa cuándo se modificó el setlist por última vez (hoy a tal
  hora, o hace cuántos días) y si está vacío o tiene menos de 10 canciones.

## v3.8.0
- Bug: la búsqueda en Spotify a veces devolvía la versión "En Vivo"/acústica/
  remix de un tema en vez de la de estudio, sin que el setlist la pidiera
  (reportado con "Te vi en un tren"). `buscar_track` ahora puntúa todos los
  candidatos con `_score_track`, penalizando etiquetas de versión (vivo,
  remix, acústico, unplugged, demo, karaoke, remaster) que no estén también
  en el texto de `canciones.txt` — si vos pedís explícitamente "... - En
  Vivo" (como varios temas de Soda Stereo en el setlist real), se respeta
  igual. Si solo existe la versión no pedida en Spotify, se usa esa antes
  que no encontrar nada.
- De paso, unificó las dos búsquedas (exacta + laxa) en una sola función de
  scoring reusada por ambas, sacando más código duplicado.

## v3.7.1
- Generalizado el aviso de rotación (antes solo Spotify) a `verificar_rotacion()`,
  reutilizado también para la API key de GetSongBPM (`GETSONGBPM_KEY_ROTATED_AT`
  / `GETSONGBPM_KEY_ROTATION_DAYS`). GetSongBPM no documenta que sus keys
  expiren — esto es un recordatorio de buena práctica, no algo que exija el
  proveedor.

## v3.7.0
- Fallback de BPM/Tonalidad vía [GetSongBPM](https://getsongbpm.com) cuando el
  `audio-features` de Spotify da 403 (endpoint verificado en vivo contra la
  API real: `type=both&lookup=song:<título> artist:<artista>`). Solo cubre
  BPM y Tonalidad — Energía/Compás/Bailabilidad/Vivacidad no tienen
  reemplazo gratuito conocido y quedan vacías si Spotify no las da.
- `LaSedlist.command`: launcher de doble clic para macOS, reemplaza el
  flujo de "F5 en Jupyter".
- Repo pasado a público (verificado que nunca tuvo secretos en el
  historial) para poder cumplir el requisito de backlink de GetSongBPM.

## v3.6.0
- Scraper híbrido de reproducciones: primero busca la canción (por ID exacto)
  en la sección "Popular" del artista, cacheada por artista para no recargar
  esa página por cada canción; si no está ahí, cae al scraping por página
  individual de siempre. Nueva columna "Método" en el CSV/reporte indica cuál
  se usó para cada canción.
- Agregado "ID Spotify" al CSV.
- Refactor: eliminada la duplicación de lógica repetida en scraper.py,
  spotify_api.py, playlist.py y main.py (ver commits para el detalle). Se
  corrigió además un bug real: "Con reproducciones" en el reporte final
  contaba mal las canciones no encontradas en Spotify.

## v3.5.0
- BPM, Popularidad, Energía, Compás, Año de lanzamiento, Bailabilidad y Vivacidad
  agregados al CSV (mismo costo de API que la Tonalidad, que ya se pedía).
- Reporte final: hora de inicio, hora de fin y duración total del proceso.
- Reporte final: duración total del setlist, BPM promedio y popularidad promedio.

## v3.4.0
- Aviso de rotación del Client Secret de Spotify (15/7/3 días antes del vencimiento
  configurado en `SPOTIFY_SECRET_ROTATED_AT`).

## v3.3.0
- Reescritura del notebook original ("Arma Playlist en Spotify - v.3.4") como paquete
  Python (`spotify_playlist_builder/`), sin cambios de funcionalidad.
- Credenciales movidas a `.env` (antes en texto plano en `credenciales.txt`).
