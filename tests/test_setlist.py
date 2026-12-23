import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from spotify_playlist_builder.songs import cargar_canciones, clave_orden
from spotify_playlist_builder.spotify_api import _mejor_track


def track(nombre, artista):
    return {"name": nombre, "artists": [{"name": artista}]}


class OrdenDelSetlist(unittest.TestCase):
    def test_subnumeros_y_aux(self):
        ordenes = ["AUX", "10", "2", "1.10", "1.2", "1", "1.1"]
        self.assertEqual(sorted(ordenes, key=clave_orden), ["1", "1.1", "1.2", "1.10", "2", "10", "AUX"])


class LecturaDelArchivo(unittest.TestCase):
    def test_evento_version_y_enlace_fijado(self):
        contenido = (
            "# Evento: Prueba\n"
            "Bloque;Orden;Canción;Artista;País;Versión;Spotify\n"
            "A;1.1;Zoom;Soda Stereo;Argentina;Vivo;https://open.spotify.com/track/40riOy7x9W7GXjyGp4pjAv\n"
        )
        with tempfile.TemporaryDirectory() as carpeta, contextlib.redirect_stdout(io.StringIO()):
            ruta = Path(carpeta) / "canciones.txt"
            ruta.write_text(contenido, encoding="utf-8")
            canciones, evento = cargar_canciones(str(ruta))
        self.assertEqual(evento, "Prueba")
        self.assertEqual(
            (canciones[0].orden, canciones[0].version, canciones[0].spotify_id),
            ("1.1", "Vivo", "40riOy7x9W7GXjyGp4pjAv"),
        )


class EleccionDeVersion(unittest.TestCase):
    def test_prefiere_estudio_salvo_que_se_pida_en_vivo(self):
        tracks = [track("Zoom - En Vivo", "Soda Stereo"), track("Zoom", "Soda Stereo")]
        self.assertEqual(_mejor_track(tracks, "Zoom", "Soda Stereo")["name"], "Zoom")
        self.assertEqual(_mejor_track(tracks, "Zoom", "Soda Stereo", "Vivo")["name"], "Zoom - En Vivo")

    def test_ignora_acentos_puntuacion_y_espacios_invisibles(self):
        casos = [
            ("Entre dos tierras", "Héroes del Silencio", "Entre dos tierras", "Heroes Del Silencio"),
            ("Cielo 2002", "Benny", "Cielo - 2002", "Benny"),
            ("Are\xa0you\xa0gonna go my way", "Lenny Kravitz", "Are You Gonna Go My Way", "Lenny Kravitz"),
        ]
        for pedido, artista, nombre, artista_spotify in casos:
            with self.subTest(pedido=pedido):
                self.assertIsNotNone(_mejor_track([track(nombre, artista_spotify)], pedido, artista))

    def test_descarta_otro_artista(self):
        self.assertIsNone(_mejor_track([track("Zoom", "Otra Banda")], "Zoom", "Soda Stereo"))


if __name__ == "__main__":
    unittest.main()
