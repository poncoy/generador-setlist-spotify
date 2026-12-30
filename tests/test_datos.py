import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from spotify_playlist_builder import main
from spotify_playlist_builder.config import Credenciales
from spotify_playlist_builder.getsongbpm import _mejor_resultado
from spotify_playlist_builder.scraper import _buscar_por_contexto_en_page_source
from spotify_playlist_builder.song_cache import clave_cache
from spotify_playlist_builder.songs import Cancion
from spotify_playlist_builder.spotify_api import SpotifyPlaylistClient, _mejor_track

ID_FIJADO = "40riOy7x9W7GXjyGp4pjAv"


def track(nombre, artista):
    return {"name": nombre, "artists": [{"name": artista}]}


def track_completo(track_id):
    url_artista = "https://open.spotify.com/artist/artista1"
    return {
        "id": track_id,
        "name": "Zoom",
        "artists": [{"id": "artista1", "name": "Soda Stereo", "external_urls": {"spotify": url_artista}}],
        "external_urls": {"spotify": f"https://open.spotify.com/track/{track_id}"},
        "duration_ms": 1000,
        "uri": f"spotify:track:{track_id}",
        "popularity": 50,
    }


def entrada_cache(track_id, **cambios):
    datos = {
        "id": track_id,
        "url": f"https://open.spotify.com/track/{track_id}",
        "artist_url": "https://open.spotify.com/artist/artista1",
        "nombre": "Zoom",
        "artista": "Soda Stereo",
        "duracion_ms": 1000,
        "uri": f"spotify:track:{track_id}",
        "genero": "Rock",
        "tonalidad": "Desconocida",
        "popularidad": 40,
        "anio_lanzamiento": "1995",
        "bpm": None,
        "energia": None,
        "compas": None,
        "bailabilidad": None,
        "vivacidad": None,
    }
    datos.update(cambios)
    return datos


def cliente(cache):
    client = SpotifyPlaylistClient(Credenciales("id", "secreto"), cache=cache)
    client.sp_search = mock.MagicMock()
    client.sp_search.track.side_effect = track_completo
    client.sp_search.artist.return_value = {"genres": ["rock"]}
    client.sp_search.audio_features.return_value = [None]
    return client


class Silencioso(unittest.TestCase):
    def setUp(self):
        salida = contextlib.redirect_stdout(io.StringIO())
        salida.__enter__()
        self.addCleanup(salida.__exit__, None, None, None)


class MarcadoresPorPalabra(unittest.TestCase):
    def test_alive_no_es_en_vivo(self):
        tracks = [track("Stayin' Alive - Live", "Bee Gees"), track("Stayin' Alive - Remastered", "Bee Gees")]
        mejor = _mejor_track(tracks, "Stayin' Alive", "Bee Gees")
        self.assertEqual(mejor["name"], "Stayin' Alive - Remastered")

    def test_version_vivo(self):
        tracks = [track("Alive", "Pearl Jam"), track("Alive - Live", "Pearl Jam")]
        self.assertEqual(_mejor_track(tracks, "Alive", "Pearl Jam", "Vivo")["name"], "Alive - Live")


class ArtistaEnGetSongBPM(unittest.TestCase):
    @staticmethod
    def resultado(artista, titulo="Zoom"):
        return {"title": titulo, "tempo": "120", "artist": {"name": artista}}

    def test_otro_artista(self):
        self.assertIsNone(_mejor_resultado([self.resultado("Otra Banda")], "Zoom", "Soda Stereo"))

    def test_varios_artistas_acentos_y_the(self):
        casos = [("A", "A, B"), ("Héroes del Silencio", "Heroes Del Silencio"), ("Beatles", "The Beatles"),
                 ("The Beatles", "Beatles")]
        for nombre, buscado in casos:
            with self.subTest(buscado=buscado):
                self.assertIsNotNone(_mejor_resultado([self.resultado(nombre)], "Zoom", buscado))


class OyentesMensuales(unittest.TestCase):
    def buscar(self, page_source):
        driver = mock.MagicMock(page_source=page_source)
        with mock.patch("spotify_playlist_builder.scraper.time.sleep"):
            return _buscar_por_contexto_en_page_source(driver)

    def test_oyentes_no_son_reproducciones(self):
        self.assertIsNone(self.buscar("<span>1,234,567 monthly listeners</span>"))
        self.assertIsNone(self.buscar("<span>1,234,567 oyentes mensuales en esta canción (track)</span>"))

    def test_reproducciones(self):
        self.assertEqual(self.buscar("<span>1,234,567 plays</span>"), 1234567)


class Cache(Silencioso):
    clave = clave_cache("Zoom", "Soda Stereo", "")

    def test_genero_desconocido_se_recupera(self):
        cache = {self.clave: entrada_cache("abc", genero="Desconocido")}
        client = cliente(cache)
        self.assertEqual(client.buscar_track("Zoom", "Soda Stereo").genero, "Rock")
        self.assertEqual(cache[self.clave]["genero"], "Rock")
        client.sp_search.artist.assert_called_once_with("artista1")

    def test_bpm_recordado_evita_segunda_consulta(self):
        client = cliente({self.clave: entrada_cache("abc")})
        cancion = Cancion("A", "1", "Zoom", "Soda Stereo")
        scraper = mock.MagicMock()
        scraper.obtener.return_value = (None, "No encontrado")
        with mock.patch.object(main, "buscar_bpm_y_tonalidad", return_value=(120.0, "Am")) as consulta:
            main.procesar_cancion(client, cancion, scraper, "clave")
            resultado = main.procesar_cancion(client, cancion, scraper, "clave")
        consulta.assert_called_once()
        self.assertEqual((resultado["BPM"], resultado["Tonalidad"]), (120.0, "Am"))

    def test_fijado_con_mismo_id_usa_el_cache(self):
        client = cliente({self.clave: entrada_cache(ID_FIJADO, bpm=120.0)})
        info = client.buscar_track("Zoom", "Soda Stereo", "", ID_FIJADO)
        self.assertEqual(info.bpm, 120.0)
        client.sp_search.artist.assert_not_called()

    def test_fijado_con_otro_id_sobrescribe(self):
        cache = {self.clave: entrada_cache("abc", bpm=120.0)}
        info = cliente(cache).buscar_track("Zoom", "Soda Stereo", "", ID_FIJADO)
        self.assertEqual((info.id, cache[self.clave]["id"], cache[self.clave]["bpm"]), (ID_FIJADO, ID_FIJADO, None))


class PlaylistsDesdeElUltimoCSV(Silencioso):
    def test_pasa_version_y_enlace_fijado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            setlist = Path(carpeta) / "canciones.txt"
            setlist.write_text(f"A;1;Zoom;Soda Stereo;Argentina;Vivo;{ID_FIJADO}\n", encoding="utf-8")
            (Path(carpeta) / "ultimo.csv").write_text(
                "Canción,Artista,URI,Reproducciones\nZoom,Soda Stereo,,No encontrada\nOtra,Banda,,No encontrada\n",
                encoding="utf-8",
            )
            with mock.patch.multiple(
                main,
                RESULTADOS_DIR=carpeta,
                CANCIONES_FILE=str(setlist),
                cargar_credenciales=mock.DEFAULT,
                SpotifyPlaylistClient=mock.DEFAULT,
                cargar_cache=mock.DEFAULT,
                guardar_cache=mock.DEFAULT,
                crear_playlist_spotify=mock.DEFAULT,
            ) as mocks, mock.patch("builtins.input", return_value="1"):
                client = mocks["SpotifyPlaylistClient"].return_value
                client.buscar_track.return_value = None
                main.playlists_desde_ultimo_csv()
        self.assertEqual(
            client.buscar_track.call_args_list,
            [mock.call("Zoom", "Soda Stereo", "Vivo", ID_FIJADO), mock.call("Otra", "Banda", "", "")],
        )


if __name__ == "__main__":
    unittest.main()
