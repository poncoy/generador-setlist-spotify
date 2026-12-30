import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from spotify_playlist_builder import main, scraper
from spotify_playlist_builder.config import Credenciales
from spotify_playlist_builder.playlist import _es_valida
from spotify_playlist_builder.songs import NO_DISPONIBLE, NO_ENCONTRADA, Cancion


class Driver(unittest.TestCase):
    def test_sin_argumentos_inseguros(self):
        with mock.patch.object(scraper.webdriver, "Chrome") as chrome:
            scraper._crear_driver()
        argumentos = chrome.call_args.kwargs["options"].arguments
        for eliminado in ("--no-sandbox", "--disable-web-security", "--allow-running-insecure-content"):
            self.assertNotIn(eliminado, argumentos)


class CancionValida(unittest.TestCase):
    def test_requiere_uri_y_haber_sido_encontrada(self):
        casos = [
            ("spotify:track:id1", "1,000,000", True),
            (None, "1,000,000", False),
            ("spotify:track:id1", NO_ENCONTRADA, False),
            ("spotify:track:id1", NO_DISPONIBLE, True),
        ]
        for uri, reproducciones, esperado in casos:
            with self.subTest(uri=uri, reproducciones=reproducciones):
                self.assertIs(_es_valida({"URI": uri, "Reproducciones": reproducciones}), esperado)


class MainCompleto(unittest.TestCase):
    def test_guarda_csv_antes_de_las_playlists_y_reporta(self):
        canciones = [Cancion(bloque="A", orden=str(n), cancion=f"Tema {n}", artista="Banda") for n in range(1, 4)]
        base = {
            "Bloque": "A", "Artista": "Banda", "Duración (HH:MM:SS)": "00:01:00", "BPM": None, "Popularidad": None,
            "URI": "spotify:track:id1", "Método": "prueba",
        }
        filas = [
            {**{c: None for c in main.COLUMNAS_RESUMEN}, **base, "Orden": c.orden, "Canción": c.cancion,
             "Reproducciones": reproducciones}
            for c, reproducciones in zip(canciones, ("1,000,000", NO_DISPONIBLE, NO_ENCONTRADA))
        ]
        csv_al_crear = []
        salida = io.StringIO()

        with tempfile.TemporaryDirectory() as carpeta:
            resultados = Path(carpeta) / "resultados"
            with mock.patch.multiple(
                main,
                RESULTADOS_DIR=str(resultados),
                CANCIONES_FILE=str(Path(carpeta) / "canciones.txt"),
                cargar_credenciales=mock.Mock(return_value=Credenciales(client_id="id", client_secret="falso")),
                verificar_rotacion_secreto=mock.Mock(),
                cargar_canciones=mock.Mock(return_value=(canciones, "Evento")),
                cargar_cache=mock.Mock(return_value={}),
                guardar_cache=mock.Mock(),
                SpotifyPlaylistClient=mock.DEFAULT,
                ReproduccionesScraper=mock.DEFAULT,
                procesar_cancion=mock.Mock(side_effect=filas),
                crear_playlist_spotify=mock.Mock(
                    side_effect=lambda *args: csv_al_crear.extend(resultados.glob("*.csv"))
                ),
            ), mock.patch("builtins.input", side_effect=["s", "1"]), contextlib.redirect_stdout(salida):
                main.main()
            guardados = list(resultados.glob("*.csv"))

        texto = salida.getvalue()
        self.assertEqual(len(guardados), 1)
        self.assertEqual(csv_al_crear, guardados)
        self.assertIn("REPORTE FINAL", texto)
        self.assertIn("Encontradas: 2/3 | Con reproducciones: 1/3", texto)


if __name__ == "__main__":
    unittest.main()
