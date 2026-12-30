# Generador de Setlist para Spotify

[![Pruebas](https://github.com/poncoy/generador-setlist-spotify/actions/workflows/tests.yml/badge.svg)](https://github.com/poncoy/generador-setlist-spotify/actions/workflows/tests.yml)

**Stack:** Python · Spotify Web API (spotipy) · Selenium · pandas · GetSongBPM

## ¿Qué hace este programa?

Tú escribes en un archivo de texto la lista de canciones de tu show (el *setlist*). El programa, solo:

1. **Busca cada canción en Spotify** y trae sus datos: duración, género, año, popularidad, tonalidad y BPM.
2. **Lee cuántas reproducciones tiene** cada una (el número que Spotify muestra en su página web).
3. **Guarda todo en un archivo CSV** (se abre con Excel o Numbers).
4. **Crea la playlist en tu cuenta de Spotify**: una sola con todo el setlist, o una por cada bloque (por ejemplo, "Bloque A" y "Bloque B").

Está pensado para bandas de covers: el BPM y la popularidad ayudan a armar el orden del show.

> **Tiempo:** unos 4 minutos para 50 canciones que ya procesaste antes. La primera vez puede tardar algo más, porque todavía no están guardadas.

## ¿Qué necesito?

| Requisito | Para qué | Cómo comprobarlo |
|---|---|---|
| Una **Mac** | El doble clic de `Execute.command` es de macOS (en otros sistemas se usa la Terminal) | — |
| **Python 3.10 o superior** | Es el lenguaje en el que está hecho el programa | En la Terminal: `python3 --version`. Si no lo tienes: [python.org/downloads](https://www.python.org/downloads/) |
| **Google Chrome** | Para leer las reproducciones desde la web de Spotify | Debe estar instalado |
| Una **cuenta de Spotify** | Para crear las playlists (sirve la gratuita) | — |
| Tu setlist en un **archivo de texto** | Es la lista de canciones | Ver [paso 6](#paso-6-escribe-tu-setlist) |

> **¿Qué es la Terminal?** Es la app de la Mac donde se escriben comandos. Para abrirla: presiona `Cmd + Espacio`, escribe **Terminal** y Enter.

---

## Instalación (se hace una sola vez)

### Paso 1. Descarga el proyecto

Opción fácil: en la página de GitHub del proyecto, botón verde **Code → Download ZIP**, y descomprime la carpeta donde quieras.

Opción con Terminal:

```bash
git clone https://github.com/poncoy/generador-setlist-spotify.git
```

### Paso 2. Instala las librerías

En la Terminal, entra a la carpeta del proyecto (escribe `cd ` con un espacio y arrastra la carpeta a la ventana de la Terminal; luego Enter) y ejecuta:

```bash
pip install -r requirements.txt
```

### Paso 3. Crea tu "app" en Spotify

Esto es **lo más importante de configurar bien**: Spotify exige que registres una pequeña "app" para dejar que un programa cree playlists en tu cuenta. Es gratis y toma 5 minutos.

1. Entra a **<https://developer.spotify.com/dashboard>** con tu cuenta de Spotify.
2. Toca **Create app**. Ponle el nombre y la descripción que quieras. En **Redirect URI** escribe `http://127.0.0.1:8888`, marca **Web API** y guarda.
3. Abre tu app. Verás la pestaña **Basic Information**:

   ![Pantalla Basic Information de la app en Spotify for Developers](docs/img/spotify-1-credenciales.png)

   - **Client ID:** cópialo con el botoncito de la derecha. Lo necesitarás en el paso 4.
   - **Client secret:** toca el ojito para mostrarlo y cópialo. **Es como una contraseña: no se lo muestres ni se lo envíes a nadie.**
   - **Web API tier** debe decir `Personal` y **Refresh token lifetime** `180 days` (son los valores normales).

4. Más abajo, en **App details**, toca **Edit** y agrega **estas 6 direcciones** en *Redirect URIs* (una por línea, exactamente así) y guarda con **Save**:

   ```
   http://127.0.0.1:8888
   http://127.0.0.1:8889
   http://127.0.0.1:9090
   http://127.0.0.1:9091
   http://127.0.0.1:8765
   http://127.0.0.1:8766
   ```

   ![Redirect URIs cargadas en App details](docs/img/spotify-2-redirect-uris.png)

   Tienen que ser `127.0.0.1` (**no** `localhost`) y sin `/` al final. El programa prueba los puertos en orden, así que basta con que uno esté libre; por eso se cargan varios.

5. Entra a la pestaña **User Management** (junto a *Basic Information*) y toca **Add new user**: pon tu nombre y **el email de tu cuenta de Spotify**. Sin esto, el inicio de sesión falla con el error *"User not registered in the Developer Dashboard"*. (Tu app permite hasta 5 usuarios.)

> Los *App scopes* que se ven en esa pantalla **no se configuran a mano**: el programa pide solo los permisos que necesita (crear playlists).

### Paso 4. Guarda tus claves en el archivo `.env`

El archivo `.env` es donde el programa lee tus claves. Nunca se sube a GitHub.

1. En la carpeta del proyecto, copia `.env.example` y renombra la copia a **`.env`** (en la Terminal: `cp .env.example .env`).
2. Ábrelo con TextEdit (o cualquier editor) y reemplaza estas dos líneas con los datos que copiaste en el paso 3:

   ```
   SPOTIFY_CLIENT_ID=pega_aquí_tu_client_id
   SPOTIFY_CLIENT_SECRET=pega_aquí_tu_client_secret
   ```

   Sin espacios alrededor del `=` y sin comillas.

3. *(Opcional, recomendado)* Para recibir avisos cuando toque revisar tus claves, agrega la fecha de hoy (año-mes-día):

   ```
   SPOTIFY_SECRET_ROTATED_AT=2026-12-12
   ```

### Paso 5. *(Opcional)* BPM y tonalidad con GetSongBPM

Spotify cerró el acceso a su dato de BPM para apps nuevas. Para no quedarte sin BPM y tonalidad, el programa puede consultarlos en [GetSongBPM](https://getsongbpm.com/api) (gratis).

1. Pide tu API key en <https://getsongbpm.com/api>. Te piden un enlace a su sitio (un "backlink"): el de este proyecto está al final de este README.
2. Te llega la key por email (hay que activarla con el enlace del mismo mail).
3. Agrégala en tu `.env`:

   ```
   GETSONGBPM_API_KEY=pega_aquí_tu_api_key
   ```

Si no lo haces, el programa funciona igual, pero las columnas de BPM y tonalidad quedan vacías.

### Paso 6. Escribe tu setlist

Copia `setlists/canciones.ejemplo.txt` a **`setlists/canciones.txt`** y reemplaza el contenido con tus canciones. Es un archivo de texto normal, una canción por línea, con las columnas separadas por `;`:

```
# Evento: Viernes en el Bar Diagonal
Bloque;Orden;Canción;Artista;País;Versión;Spotify
A;1;Come Together;The Beatles;United Kingdom;;
A;2;Black Magic Woman;Santana;Mexico;;
A;3;El tiempo;Afrodisiaco;Peru;;https://open.spotify.com/track/6A7EtkhzaIAI0I5qCoVdMS
B;1;Born to Be Wild;Steppenwolf;United States;;
B;AUX;Crazy Little Thing Called Love;Queen;United Kingdom;Vivo;
```

| Columna | ¿Obligatoria? | Qué poner |
|---|---|---|
| **Bloque** | Sí | Una letra o nombre para agrupar canciones (A, B, ...). Si eliges "una playlist por bloque", se crea una por cada bloque. |
| **Orden** | Sí | Un número (1, 2, 3...), un subnúmero para canciones que van seguidas (1.1, 1.2, 1.3) o `AUX`. Las `AUX` (canciones de reserva) van al final de su bloque. |
| **Canción** | Sí | El título. |
| **Artista** | Sí | La banda o el artista. |
| **País** | No | Solo es una referencia tuya; el programa no la usa. |
| **Versión** | No | Escribe `Vivo` si quieres la versión en vivo. Si la dejas vacía, el programa prefiere la versión de estudio. |
| **Spotify** | No | Pega aquí el enlace de **una versión exacta** de Spotify (ver abajo). Úsalo cuando el programa elige una versión que no es la que quieres. |

- La primera línea `# Evento: ...` es el nombre del evento; se usa para nombrar las playlists.
- Las columnas **País, Versión y Spotify** puedes omitirlas (alcanza con las 4 primeras).
- Si un bloque se llama `Sin Bloque`, sus canciones se mezclan en orden aleatorio.

**¿Cómo obtengo el enlace exacto de una canción?** En la app de Spotify: clic derecho sobre la canción → **Compartir** → **Copiar enlace de la canción**. Pégalo en la columna *Spotify*. Con eso el programa usa **exactamente** esa grabación y se salta la búsqueda. Es la solución cuando Spotify tiene varias copias del mismo tema y el programa elige la que no es.

---

## Cómo usarlo

### Con doble clic (Mac)

Abre la carpeta del proyecto y haz **doble clic en `Execute.command`**. Se abre la Terminal y el programa arranca solo.

> La primera vez, macOS puede bloquearlo por seguridad. Si pasa: clic derecho sobre el archivo → **Abrir** → **Abrir**.

### Con la Terminal

```bash
python3 -m spotify_playlist_builder
```

### Qué vas a ver, paso a paso

1. **Aviso del setlist:** te dice cuándo se modificó `canciones.txt` por última vez y si está vacío o muy corto. Sirve para no procesar por error un setlist viejo.
2. **"¿Continuar con la autenticación? (s/n)"** → responde `s`. Se abre el navegador con la página de Spotify pidiendo permiso para crear playlists; toca **Aceptar**. (Si respondes `n`, igual se genera el CSV, pero no se crean playlists.)
3. **"¿Playlist única (1) o una por bloque (2)?"** → elige `1` o `2`.
4. **Espera unos minutos.** Verás cada canción a medida que se procesa. No cierres la ventana.
5. **Resultado:** se guarda el CSV, se crean las playlists en tu Spotify (te muestra los enlaces) y aparece el **Reporte final**:

![Reporte final en la Terminal](docs/img/reporte-final.png)

Cómo leer el reporte:

| Línea | Significado |
|---|---|
| **Encontradas: 39/42** | Cuántas canciones se encontraron en Spotify. |
| **Con reproducciones: 39/42** | De las encontradas, a cuántas se les pudo leer el número de reproducciones. |
| **Método de reproducciones** | De dónde salió el número. *Popular del artista* es lo más rápido; *Página individual* es el plan B. |
| **No encontrada: 3** | Canciones que no aparecieron en Spotify. **Debajo de esa línea, el programa lista cuáles son** (bloque, orden, título y artista) para que las revises. |
| **Duración total / BPM promedio / Popularidad promedio** | Resumen del setlist completo. |

**Si hay canciones no encontradas**, el reporte las lista así:

```
❌ No encontradas en Spotify (2):
   - [A 4] Mucho mejor — Los Rodríguez
   - [B 3] Un vino una cerveza — Pedro Suárez-Vértiz
```

Revisa que el título y el artista estén bien escritos en `canciones.txt`, o pega el enlace exacto en la columna *Spotify*.

### Dónde quedan los resultados

- **El CSV:** en la carpeta `resultados/`, con un nombre como `spotify_direct_3.12.1_20261211_175350_11min31seg.csv`.
- **Las playlists:** en tu cuenta de Spotify, en *Tu biblioteca*. Así se ve una playlist creada por el programa, en el mismo orden del setlist:

![Playlist del bloque A creada por el programa](docs/img/resultado-spotify.png)

El CSV trae, por canción:

| Columna | Qué es |
|---|---|
| Bloque, Orden, Canción, Artista | Los datos de tu setlist (con el nombre oficial que tiene en Spotify). |
| Reproducciones | Número de reproducciones que muestra Spotify. |
| Duración | En formato HH:MM:SS. |
| Género, Año | Género principal del artista y año de lanzamiento. |
| Popularidad | De 0 a 100, según Spotify. Indica qué tan conocido es el tema. |
| BPM, Tonalidad | Tempo y tono de la canción (vía GetSongBPM). |
| Energía, Compás, Bailabilidad, Vivacidad | Solo se completan si Spotify da acceso (a apps nuevas no se lo da; quedan vacías). |
| URL, URI, ID Spotify | Para abrir la canción exacta. |
| Método | De dónde salió el número de reproducciones. |

---

## Mantenimiento

### Comprobar que todo sigue funcionando

Antes de un evento (sobre todo si pasaron semanas desde la última vez), ejecuta:

```bash
python3 -m spotify_playlist_builder --check
```

En unos 30 segundos prueba tus claves, la conexión con Spotify, la lectura de reproducciones y GetSongBPM, y marca con ❌ lo que esté roto. Si todo está bien, termina con **🎉 Todo funciona.**

### Avisos de claves

Si completaste `SPOTIFY_SECRET_ROTATED_AT` en `.env`, el programa te avisa cuando faltan 15, 7 y 3 días para cumplirse 90 días desde esa fecha. **Es solo un recordatorio de buena práctica:** Spotify no vence el Client secret por sí solo, y nada se rompe si lo ignoras. Lo mismo vale para `GETSONGBPM_KEY_ROTATED_AT` con la key de GetSongBPM.

Para cambiar la clave de Spotify: Dashboard → tu app → pestaña *Basic Information* → *View client secret*, y desde ahí genera uno nuevo; pega el nuevo valor en `.env` y actualiza la fecha.

### Autorización de Spotify

Pasados 180 días sin usarla, Spotify pide autorizar la cuenta de nuevo. El programa vuelve a abrir el navegador solo.

---

## Problemas frecuentes

| Qué ves | Causa y solución |
|---|---|
| **INVALID_CLIENT: Invalid redirect URI** al autorizar | Faltan las *Redirect URIs* del [paso 3](#paso-3-crea-tu-app-en-spotify). Deben ser exactamente `http://127.0.0.1:PUERTO`, no `localhost`. |
| **User not registered in the Developer Dashboard** | Tu email no está en *User Management* ([paso 3.5](#paso-3-crea-tu-app-en-spotify)). |
| **No se encontraron SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET** | No existe el archivo `.env` o está mal escrito ([paso 4](#paso-4-guarda-tus-claves-en-el-archivo-env)). |
| Una canción sale **"No encontrada"** | Revisa el título y el artista en `canciones.txt`, o pega el enlace exacto en la columna *Spotify*. |
| Sale **la versión equivocada** (en vivo en vez de estudio, o al revés) | Pon `Vivo` en la columna *Versión* para forzar la en vivo, o pega el enlace exacto en la columna *Spotify*. |
| Reproducciones **"No disponible"** en muchas canciones | Spotify pudo haber cambiado su página web. Al final del reporte aparece un aviso 🚨 grande; corre `--check` y avísale al autor. |
| **BPM y tonalidad vacíos** | Falta la API key de GetSongBPM ([paso 5](#paso-5-opcional-bpm-y-tonalidad-con-getsongbpm)). |
| Un aviso con **403** de `audio-features` | Es normal y esperado: Spotify no da ese dato a apps nuevas. No es un error. |
| Falló la creación de playlist, ¿perdí todo? | No: el CSV se guarda **antes** de crear las playlists. Para crearlas desde el último CSV, sin repetir todo: `python3 -m spotify_playlist_builder --playlists`. |
| Una canción quedó mal guardada de una corrida anterior | Los datos se recuerdan en `.cache_canciones.json`. Borra ese archivo (se regenera solo) o fija la canción con el enlace en la columna *Spotify*. |

---

## Datos técnicos (para desarrolladores)

Pruebas (setlist, elección de versión, errores de red, reproducciones, BPM, caché y reporte; no usan red ni claves):

```bash
python3 -m unittest discover -s tests
```

```
Execute.command                # doble clic para correr todo (macOS)
spotify_playlist_builder/      # el paquete (main, spotify_api, scraper, songs, getsongbpm, check...)
setlists/
  canciones.ejemplo.txt        # plantilla de formato (versionada)
  canciones.txt                # tu setlist real (gitignored)
resultados/                    # CSV generados (gitignored)
docs/img/                      # capturas de este README
tests/                         # pruebas automáticas
requirements.txt               # dependencias con rango de versiones
requirements.lock              # versiones exactas con las que se probó
CHANGELOG.md                   # historial de cambios
```

- **Spotify Web API** (con `spotipy`) para buscar tracks y crear playlists.
- **Selenium + Chrome headless** para leer las reproducciones de la web de Spotify (la API pública no las expone): primero la sección "Popular" del artista y, si el tema no está ahí, su página individual. Puede romperse si Spotify cambia su HTML.
- **GetSongBPM** como alternativa de BPM/tonalidad cuando `audio-features` da 403 (apps sin *Extended Quota Mode* desde nov-2024).
- **Caché** persistente (`.cache_canciones.json`) con los datos que no cambian entre corridas (incluido el BPM); la popularidad y las reproducciones se piden siempre frescas.
- Si una actualización de librerías rompe algo: `pip install -r requirements.lock`.
- Proyecto personal para uso propio y bajo demanda; no está pensado para correr a gran escala.

---

Datos de BPM y tonalidad: [GetSongBPM.com](https://getsongbpm.com)
