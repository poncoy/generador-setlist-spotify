"""Fallback de BPM y tonalidad vía GetSongBPM.com.

Se usa cuando el audio-features de Spotify no está disponible (403 para apps
sin Extended Quota Mode, ver README). Requiere una API key gratuita propia
registrada en https://getsongbpm.com/api (GETSONGBPM_API_KEY en .env).

Atribución de datos: https://getsongbpm.com
"""

import requests

from .spotify_api import _normalizar

BASE_URL = "https://api.getsong.co/search/"


def _mejor_resultado(resultados: list[dict], cancion: str, artista: str) -> dict | None:
    """Entre los resultados con tempo real (no nulo) y del artista buscado
    (o de alguno de ellos, si vienen varios), prioriza el título igual y luego
    el artista exactamente igual. None si ninguno es del artista."""
    cancion_norm, artista_norm = _normalizar(cancion), _normalizar(artista)

    def coincide(resultado: dict) -> bool:
        nombre = _normalizar(resultado["artist"]["name"])
        return bool(nombre) and (
            f" {nombre} " in f" {artista_norm} " or f" {artista_norm} " in f" {nombre} "
        )

    candidatos = [r for r in resultados if r.get("tempo") and coincide(r)]
    if not candidatos:
        return None
    return min(
        candidatos,
        key=lambda r: (
            _normalizar(r["title"]) != cancion_norm,
            _normalizar(r["artist"]["name"]) != artista_norm,
        ),
    )


def buscar_bpm_y_tonalidad(api_key: str, cancion: str, artista: str) -> tuple[float | None, str | None]:
    """Devuelve (bpm, tonalidad) desde GetSongBPM, o (None, None) si no hay dato."""
    try:
        respuesta = requests.get(
            BASE_URL,
            params={"api_key": api_key, "type": "both", "lookup": f"song:{cancion} artist:{artista}"},
            timeout=10,
        )
        respuesta.raise_for_status()
        datos = respuesta.json()

        resultados = datos.get("search")
        if not isinstance(resultados, list):
            return None, None

        mejor = _mejor_resultado(resultados, cancion, artista)
        if not mejor:
            return None, None

        bpm = float(mejor["tempo"]) if mejor.get("tempo") else None
        tonalidad = mejor.get("key_of") or None
        return bpm, tonalidad
    except Exception as e:
        # No imprimir la excepción: su texto puede incluir la URL con la api_key.
        detalle = type(e).__name__
        respuesta_error = getattr(e, "response", None)
        if respuesta_error is not None:
            detalle += f" (HTTP {respuesta_error.status_code})"
        print(f"   ⚠️ Error consultando GetSongBPM: {detalle}")
        return None, None
