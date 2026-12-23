"""Autotest rápido (`--check`): verifica credenciales, búsqueda, scraper y GetSongBPM."""

from .config import cargar_credenciales
from .getsongbpm import buscar_bpm_y_tonalidad
from .scraper import METODO_NO_ENCONTRADO, ReproduccionesScraper
from .secret_rotation import verificar_rotacion_secreto
from .spotify_api import SpotifyPlaylistClient

CANCION_PRUEBA = "Come Together"
ARTISTA_PRUEBA = "The Beatles"


def _resultado(ok: bool, mensaje: str) -> bool:
    print(f"{'✅' if ok else '❌'} {mensaje}")
    return ok


def verificar() -> bool:
    print("🩺 Chequeo rápido del sistema\n")
    credenciales = cargar_credenciales()
    if not _resultado(credenciales is not None, "Credenciales de Spotify en .env"):
        return False
    verificar_rotacion_secreto(credenciales)

    # cache vacío a propósito: tiene que pegarle de verdad a Spotify
    try:
        track = SpotifyPlaylistClient(credenciales, cache={}).buscar_track(CANCION_PRUEBA, ARTISTA_PRUEBA)
    except Exception as e:
        return _resultado(False, f"API de Spotify: {e}")
    if not _resultado(track is not None, "API de Spotify (búsqueda de un tema conocido)"):
        return False

    scraper = ReproduccionesScraper()
    try:
        reproducciones, metodo = scraper.obtener(track.id, track.url, track.artist_url, track.nombre)
    except Exception as e:
        reproducciones, metodo = None, f"error: {e}"
    finally:
        scraper.cerrar()
    scraper_ok = _resultado(
        reproducciones is not None and metodo != METODO_NO_ENCONTRADO,
        f"Scraper de reproducciones ({reproducciones:,} vía '{metodo}')" if reproducciones else
        f"Scraper de reproducciones ({metodo}) — Spotify probablemente cambió su HTML",
    )

    if credenciales.getsongbpm_api_key:
        bpm, _ = buscar_bpm_y_tonalidad(credenciales.getsongbpm_api_key, CANCION_PRUEBA, ARTISTA_PRUEBA)
        bpm_ok = _resultado(bpm is not None, "GetSongBPM (BPM/tonalidad)")
    else:
        print("➖ GetSongBPM: sin API key, se omite")
        bpm_ok = True

    todo_ok = scraper_ok and bpm_ok
    print("\n" + ("🎉 Todo funciona." if todo_ok else "⚠️  Hay algo roto, revisa lo marcado con ❌."))
    return todo_ok
