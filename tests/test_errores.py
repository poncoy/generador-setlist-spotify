import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import requests

from spotify_playlist_builder import getsongbpm, scraper
from spotify_playlist_builder.main import procesar_cancion
from spotify_playlist_builder.songs import Cancion, cargar_canciones

CANCION = Cancion(bloque="A", orden="1", cancion="Zoom", artista="Soda Stereo")


def track_falso():
    return SimpleNamespace(
        id="id1", nombre="Zoom", artista="Soda Stereo", url="url", artist_url="artista", uri="spotify:track:id1",
        genero="Rock", tonalidad="Do", bpm=120, popularidad=50, energia=None, compas=None,
        anio_lanzamiento="1995", bailabilidad=None, vivacidad=None, duracion_ms=1000,
    )


class Scraper(unittest.TestCase):
    def test_driver_con_ventana_ancha(self):
        with mock.patch.object(scraper.webdriver, "Chrome") as chrome:
            scraper._crear_driver()
        self.assertIn("--window-size=1920,1080", chrome.call_args.kwargs["options"].arguments)

    def test_espera_usa_estadisticas_y_tolera_elemento_obsoleto(self):
        obsoleto = mock.Mock(text="1,000,000")
        obsoleto.is_displayed.side_effect = Exception("obsoleto")
        visible = mock.Mock(text="2,000,000")
        visible.is_displayed.return_value = True
        driver = mock.Mock()
        driver.find_element.return_value.find_elements.return_value = []
        driver.find_elements.return_value = [obsoleto, visible]
        with mock.patch.object(scraper.time, "sleep"):
            self.assertEqual(scraper._esperar_reproducciones(driver, timeout=0.5), 2_000_000)


class ErroresPorCancion(unittest.TestCase):
    def test_timeout_al_buscar_deja_fila_sin_uri(self):
        client = mock.Mock()
        client.buscar_track.side_effect = requests.exceptions.ReadTimeout()
        with contextlib.redirect_stdout(io.StringIO()):
            fila = procesar_cancion(client, CANCION, mock.Mock())
        self.assertEqual(
            (fila["URI"], fila["Reproducciones"], fila["Método"]), (None, "No encontrada", "Error al buscar")
        )

    def test_error_del_scraper_conserva_datos_de_spotify(self):
        client = mock.Mock()
        client.buscar_track.return_value = track_falso()
        lector = mock.Mock()
        lector.obtener.side_effect = RuntimeError("Chrome")
        with contextlib.redirect_stdout(io.StringIO()):
            fila = procesar_cancion(client, CANCION, lector)
        self.assertEqual(
            (fila["URI"], fila["Reproducciones"], fila["Método"]),
            ("spotify:track:id1", "No disponible", scraper.METODO_NO_ENCONTRADO),
        )


class GetSongBPM(unittest.TestCase):
    def _consultar(self, **get):
        salida = io.StringIO()
        with mock.patch.object(getsongbpm.requests, "get", **get), contextlib.redirect_stdout(salida):
            resultado = getsongbpm.buscar_bpm_y_tonalidad("CLAVE-FALSA", "Zoom", "Soda Stereo")
        return resultado, salida.getvalue()

    def test_no_muestra_la_api_key(self):
        url = f"{getsongbpm.BASE_URL}?api_key=CLAVE-FALSA"
        respuesta = requests.Response()
        respuesta.status_code = 401
        respuesta.url = url
        casos = {
            "HTTPError (HTTP 401)": {"return_value": respuesta},
            "ConnectionError": {"side_effect": requests.exceptions.ConnectionError(url)},
        }
        for esperado, get in casos.items():
            with self.subTest(esperado=esperado):
                resultado, salida = self._consultar(**get)
                self.assertEqual(resultado, (None, None))
                self.assertIn(esperado, salida)
                self.assertNotIn("CLAVE-FALSA", salida)

    def test_respuesta_con_forma_inesperada(self):
        for datos in ([], {"search": ["texto"]}, {"search": [{"tempo": "x", "artist": {"name": ""}, "title": ""}]}):
            with self.subTest(datos=datos):
                respuesta = mock.Mock()
                respuesta.json.return_value = datos
                self.assertEqual(self._consultar(return_value=respuesta)[0], (None, None))


class AvisosDelSetlist(unittest.TestCase):
    def test_avisa_linea_mala_y_artista_vacio(self):
        lineas = [f"A;{n};Tema {n};Banda" for n in range(1, 8)] + ["linea mala", "A;9;Zoom;"]
        salida = io.StringIO()
        with tempfile.TemporaryDirectory() as carpeta, contextlib.redirect_stdout(salida):
            ruta = Path(carpeta) / "canciones.txt"
            ruta.write_text("\n".join(lineas), encoding="utf-8")
            canciones, _ = cargar_canciones(str(ruta))
        self.assertEqual(len(canciones), 7)
        self.assertIn("Línea 8 ignorada (formato incorrecto)", salida.getvalue())
        self.assertIn("Línea 9 ignorada (canción o artista vacío)", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
