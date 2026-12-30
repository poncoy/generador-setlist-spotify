"""Punto de entrada: procesa el setlist, obtiene datos de Spotify y arma la(s) playlist(s)."""

import glob
import os
import time
from datetime import datetime

import pandas as pd

from . import __version__
from .config import CANCIONES_FILE, RESULTADOS_DIR, cargar_credenciales
from .getsongbpm import buscar_bpm_y_tonalidad
from .playlist import crear_playlist_spotify
from .scraper import METODO_NO_ENCONTRADO, ReproduccionesScraper
from .secret_rotation import verificar_rotacion_secreto
from .song_cache import cargar_cache, guardar_cache
from .songs import NO_DISPONIBLE, NO_ENCONTRADA, Cancion, cargar_canciones
from .spotify_api import SpotifyPlaylistClient, ms_a_hhmss

# Si menos de esta fracción de las canciones encontradas trae reproducciones, se avisa.
UMBRAL_SCRAPER_ROTO = 0.5

COLUMNAS_RESUMEN = [
    "Bloque",
    "Orden",
    "Canción",
    "Artista",
    "Reproducciones",
    "Duración (HH:MM:SS)",
    "Género",
    "Tonalidad",
    "BPM",
    "Popularidad",
    "Energía",
    "Compás",
    "Año",
    "Bailabilidad",
    "Vivacidad",
    "Método",
]


def procesar_cancion(
    client: SpotifyPlaylistClient,
    cancion: Cancion,
    scraper: ReproduccionesScraper,
    getsongbpm_api_key: str | None = None,
) -> dict:
    """Busca una canción en Spotify y le suma el conteo de reproducciones scrapeado."""
    print(f"🔍 Buscando: '{cancion.cancion}' por '{cancion.artista}'")

    resultado = {
        "Bloque": cancion.bloque,
        "Orden": cancion.orden,
        "Canción": cancion.cancion,
        "Artista": cancion.artista,
        "Reproducciones": NO_ENCONTRADA,
        "Duración (HH:MM:SS)": "00:00:00",
        "Género": "Desconocido",
        "Tonalidad": "Desconocida",
        "BPM": None,
        "Popularidad": None,
        "Energía": None,
        "Compás": None,
        "Año": "Desconocido",
        "Bailabilidad": None,
        "Vivacidad": None,
        "URL": None,
        "URI": None,
        "ID Spotify": None,
        "Método": "No encontrada",
    }

    try:
        track = client.buscar_track(cancion.cancion, cancion.artista, cancion.version, cancion.spotify_id)
    except Exception as e:
        print(f"   ⚠️ Error al buscar en Spotify: {type(e).__name__}")
        resultado["Método"] = "Error al buscar"
        return resultado
    if not track:
        return resultado

    print(
        f"   📍 {track.nombre} - {track.artista} | Género: {track.genero} | Tonalidad: {track.tonalidad} "
        f"| BPM: {track.bpm} | Popularidad: {track.popularidad}"
    )
    try:
        reproducciones, metodo = scraper.obtener(track.id, track.url, track.artist_url, track.nombre)
    except Exception as e:
        print(f"   ⚠️ Error al leer reproducciones: {type(e).__name__}")
        reproducciones, metodo = None, METODO_NO_ENCONTRADO

    resultado.update(
        Canción=track.nombre,
        Artista=track.artista,
        Reproducciones=f"{reproducciones:,}" if reproducciones else NO_DISPONIBLE,
        Género=track.genero,
        Tonalidad=track.tonalidad,
        BPM=track.bpm,
        Popularidad=track.popularidad,
        Energía=track.energia,
        Compás=track.compas,
        Año=track.anio_lanzamiento,
        Bailabilidad=track.bailabilidad,
        Vivacidad=track.vivacidad,
        URL=track.url,
        URI=track.uri,
        Método=metodo,
    )
    resultado["ID Spotify"] = track.id
    resultado["Duración (HH:MM:SS)"] = ms_a_hhmss(track.duracion_ms)

    if track.bpm is None and getsongbpm_api_key:
        bpm, tonalidad = buscar_bpm_y_tonalidad(getsongbpm_api_key, track.nombre, track.artista)
        if bpm is not None:
            print(f"   🥁 BPM/tonalidad vía GetSongBPM: {bpm} / {tonalidad}")
            resultado["BPM"] = bpm
            resultado["Tonalidad"] = tonalidad or resultado["Tonalidad"]
            client.recordar_bpm(cancion.cancion, cancion.artista, cancion.version, bpm, tonalidad)

    return resultado


def _preguntar_si_no(mensaje: str) -> bool:
    return input(mensaje).strip().lower() in ("s", "si", "y", "yes")


def _preguntar_una_por_bloque() -> bool:
    opcion = input("\n¿Playlist única (1) o una por bloque (2)?: ").strip()
    return opcion == "2"


def _resumen_bloques(canciones: list[Cancion]) -> dict[str, int]:
    resumen: dict[str, int] = {}
    for c in canciones:
        resumen[c.bloque] = resumen.get(c.bloque, 0) + 1
    return resumen


def _formato_duracion(segundos: float, separador: str = " ") -> str:
    """Formatea una duración en segundos como 'Xh Ym Zs', escalando a horas si hace falta."""
    segundos = int(segundos)
    horas, resto = divmod(segundos, 3600)
    minutos, segs = divmod(resto, 60)
    partes = []
    if horas:
        partes.append(f"{horas}h")
    if horas or minutos:
        partes.append(f"{minutos}min")
    partes.append(f"{segs}seg")
    return separador.join(partes)


def _hhmss_a_segundos(hhmmss: str) -> int:
    try:
        horas, minutos, segundos = (int(p) for p in hhmmss.split(":"))
        return horas * 3600 + minutos * 60 + segundos
    except (ValueError, AttributeError):
        return 0


MINIMO_CANCIONES_SIN_AVISO = 10


def _lineas_canciones_con_problemas(df: pd.DataFrame) -> list[str]:
    """Lista, para el reporte final, qué canciones no se encontraron en Spotify y
    cuáles se encontraron pero sin número de reproducciones."""
    lineas = []
    grupos = (
        (NO_ENCONTRADA, "❌ No encontradas en Spotify"),
        (NO_DISPONIBLE, "⚠️  Encontradas, pero sin reproducciones"),
    )
    for valor, titulo in grupos:
        filas = df[df["Reproducciones"] == valor]
        if filas.empty:
            continue
        lineas.append(f"{titulo} ({len(filas)}):")
        for _, fila in filas.iterrows():
            lineas.append(f"   - [{fila['Bloque']} {fila['Orden']}] {fila['Canción']} — {fila['Artista']}")
    return lineas


def _mensajes_estado_setlist(ruta: str, canciones: list[Cancion]) -> list[str]:
    """Arma los avisos de cuándo se actualizó el setlist por última vez, y si
    está vacío o tiene pocas canciones (posible setlist incompleto). Se
    imprimen al arrancar y de nuevo en el reporte final, para que no se
    pierdan entre el resto de la salida en setlists largos."""
    mensajes = []
    if os.path.exists(ruta):
        mtime = datetime.fromtimestamp(os.path.getmtime(ruta))
        hoy = datetime.now().date()
        if mtime.date() == hoy:
            mensajes.append(f"🗓️  Setlist actualizado hoy a las {mtime.strftime('%H:%M')}")
        else:
            dias = (hoy - mtime.date()).days
            unidad = "día" if dias == 1 else "días"
            mensajes.append(
                f"🗓️  Setlist actualizado por última vez el {mtime.strftime('%d/%m/%Y')} a las "
                f"{mtime.strftime('%H:%M')} (hace {dias} {unidad})"
            )

    if not canciones:
        mensajes.append("⚠️  El setlist está vacío.")
    elif len(canciones) < MINIMO_CANCIONES_SIN_AVISO:
        mensajes.append(
            f"⚠️  Solo hay {len(canciones)} canciones cargadas (menos de {MINIMO_CANCIONES_SIN_AVISO}) — ¿es la lista completa?"
        )

    return mensajes


def playlists_desde_ultimo_csv() -> None:
    """Crea la(s) playlist(s) con el último CSV, sin repetir el scraping. Las
    canciones que habían quedado sin encontrar se vuelven a buscar."""
    archivos = glob.glob(os.path.join(RESULTADOS_DIR, "*.csv"))
    if not archivos:
        print(f"❌ No hay ningún CSV en '{RESULTADOS_DIR}/'. Ejecuta primero el programa normal.")
        return
    ultimo = max(archivos, key=os.path.getmtime)
    print(f"📄 Usando {ultimo}")

    credenciales = cargar_credenciales()
    if not credenciales:
        return
    canciones, nombre_evento = cargar_canciones(CANCIONES_FILE)
    del_setlist = {(c.cancion, c.artista): c for c in canciones}
    filas = pd.read_csv(ultimo, dtype=str, keep_default_na=False).to_dict("records")

    cache_canciones = cargar_cache()
    client = SpotifyPlaylistClient(credenciales, cache=cache_canciones)
    for fila in filas:
        if fila["URI"]:
            continue
        print(f"🔍 Buscando de nuevo: '{fila['Canción']}' por '{fila['Artista']}'")
        cancion = del_setlist.get((fila["Canción"], fila["Artista"]))
        version, spotify_id = (cancion.version, cancion.spotify_id) if cancion else ("", "")
        track = client.buscar_track(fila["Canción"], fila["Artista"], version, spotify_id)
        if track:
            fila.update(URI=track.uri, Reproducciones=NO_DISPONIBLE)
    guardar_cache(cache_canciones)

    if not client.autenticar_usuario():
        return
    crear_playlist_spotify(client, nombre_evento, filas, _preguntar_una_por_bloque())


def _guardar_csv(df: pd.DataFrame, hora_fin: datetime, total_time: float) -> str:
    timestamp = hora_fin.strftime("%Y%m%d_%H%M%S")
    os.makedirs(RESULTADOS_DIR, exist_ok=True)
    nombre_archivo = f"spotify_direct_{__version__}_{timestamp}_{_formato_duracion(total_time, separador='')}.csv"
    archivo_salida = os.path.join(RESULTADOS_DIR, nombre_archivo)
    df.to_csv(archivo_salida, index=False, encoding="utf-8")
    return archivo_salida


def _imprimir_reporte_final(
    df: pd.DataFrame, mensajes_setlist: list[str], hora_inicio: datetime, hora_fin: datetime, total_time: float
) -> None:
    sin_dato = {NO_ENCONTRADA, NO_DISPONIBLE}
    encontradas = (df["Reproducciones"] != NO_ENCONTRADA).sum()
    con_numeros = (~df["Reproducciones"].isin(sin_dato)).sum()

    print("\n" + "=" * 100)
    print("📋 REPORTE FINAL")
    print("=" * 100)
    for mensaje in mensajes_setlist:
        print(mensaje)
    print(f"🕐 Inicio:    {hora_inicio.strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"🕐 Fin:       {hora_fin.strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"⏱️  Duración:  {_formato_duracion(total_time)} para {len(df)} canciones")
    print(f"📈 Encontradas: {encontradas}/{len(df)} | Con reproducciones: {con_numeros}/{len(df)}")
    for linea in _lineas_canciones_con_problemas(df):
        print(linea)

    print("📡 Método de reproducciones:")
    for metodo, cantidad in df["Método"].value_counts().items():
        print(f"   {metodo}: {cantidad}")
    if encontradas and con_numeros / encontradas < UMBRAL_SCRAPER_ROTO:
        print("\n" + "🚨" * 20)
        print(f"🚨 Solo {con_numeros} de {encontradas} canciones encontradas tienen reproducciones.")
        print("🚨 El scraper probablemente está roto (Spotify cambió su HTML).")
        print("🚨 Ejecuta `python3 -m spotify_playlist_builder --check` para diagnosticarlo.")
        print("🚨" * 20 + "\n")

    duracion_setlist_seg = sum(_hhmss_a_segundos(d) for d in df["Duración (HH:MM:SS)"])
    print(f"🎼 Duración total del setlist: {_formato_duracion(duracion_setlist_seg)}")

    bpm_promedio = df["BPM"].dropna()
    if len(bpm_promedio):
        print(f"🥁 BPM promedio: {bpm_promedio.mean():.0f} (min {bpm_promedio.min():.0f} / max {bpm_promedio.max():.0f})")

    popularidad_promedio = df["Popularidad"].dropna()
    if len(popularidad_promedio):
        print(f"🔥 Popularidad promedio: {popularidad_promedio.mean():.0f}/100")


def main() -> pd.DataFrame | None:
    print(f"🎵 Spotify Playlist Builder v{__version__}")

    credenciales = cargar_credenciales()
    if not credenciales:
        return None
    verificar_rotacion_secreto(credenciales)

    canciones, nombre_evento = cargar_canciones(CANCIONES_FILE)
    mensajes_setlist = _mensajes_estado_setlist(CANCIONES_FILE, canciones)
    for mensaje in mensajes_setlist:
        print(mensaje)
    if not canciones:
        print(f"❌ No se pudieron cargar canciones desde '{CANCIONES_FILE}'")
        print("📝 Formato esperado:")
        print("   # Evento: Nombre del Evento")
        print("   Bloque;Orden;Canción;Artista")
        print("   B1;1;Nombre canción;Nombre artista")
        return None

    print(f"✅ {len(canciones)} canciones cargadas | Evento: {nombre_evento or 'sin nombre'}")
    for bloque, cantidad in sorted(_resumen_bloques(canciones).items()):
        print(f"   - {bloque}: {cantidad} canciones")

    cache_canciones = cargar_cache()
    client = SpotifyPlaylistClient(credenciales, cache=cache_canciones)

    print("\n🔐 Para crear la(s) playlist(s) hace falta autorizar tu cuenta de Spotify.")
    spotify_user_ok = False
    if _preguntar_si_no("¿Continuar con la autenticación? (s/n): "):
        spotify_user_ok = client.autenticar_usuario()
    else:
        print("⚠️  Continuando solo con extracción de datos (sin crear playlist)")

    multiples_playlists = False
    if spotify_user_ok:
        multiples_playlists = _preguntar_una_por_bloque()

    print("\n🔍 Procesando canciones (Chrome headless para leer reproducciones)...")
    hora_inicio = datetime.now()
    start_time = time.time()
    scraper = ReproduccionesScraper()
    try:
        resultados = [procesar_cancion(client, c, scraper, credenciales.getsongbpm_api_key) for c in canciones]
    finally:
        scraper.cerrar()
        guardar_cache(cache_canciones)
    total_time = time.time() - start_time
    hora_fin = datetime.now()

    df = pd.DataFrame(resultados)
    print("\n" + "=" * 100)
    print(df[COLUMNAS_RESUMEN].to_string(index=False))

    archivo_salida = _guardar_csv(df, hora_fin, total_time)
    print(f"\n💾 Guardado en: {archivo_salida}")

    if spotify_user_ok:
        crear_playlist_spotify(client, nombre_evento, resultados, multiples_playlists)

    _imprimir_reporte_final(df, mensajes_setlist, hora_inicio, hora_fin, total_time)

    return df


if __name__ == "__main__":
    main()
