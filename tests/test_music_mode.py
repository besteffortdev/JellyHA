"""Tests for music support: album/artist queues, search_media results, music WS command."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import tests.ha_mock  # noqa: F401,E402

from custom_components.jellyha import browse_media  # noqa: E402
from custom_components.jellyha.media_player import (  # noqa: E402
    MUSIC_QUEUE_LIMIT,
    _async_resolve_music_queue,
    _music_queue_category,
    _search_media_children,
)
from custom_components.jellyha.websocket import websocket_get_music_items  # noqa: E402

ALBUM_ID = "0123456789abcdef0123456789abcdef"


class FakeBrowseMedia:
    """Stand-in for HA's BrowseMedia that keeps its keyword arguments."""

    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class TestMusicQueueCategory(unittest.TestCase):
    def test_category_wins(self):
        self.assertEqual(_music_queue_category("album", "track"), "album")

    def test_falls_back_to_media_type(self):
        self.assertEqual(_music_queue_category("item", "artist"), "artist")
        self.assertEqual(_music_queue_category("item", "playlist"), "playlist")

    def test_non_music_returns_none(self):
        self.assertIsNone(_music_queue_category("item", "movie"))
        self.assertIsNone(_music_queue_category("track", None))


class TestResolveMusicQueue(unittest.IsolatedAsyncioTestCase):
    def _api(self, items):
        api = MagicMock()
        api._request = AsyncMock(return_value={"Items": items})
        return api

    async def test_album_queries_tracks_in_disc_order(self):
        api = self._api([{"Id": "t1"}, {"Id": "t2"}, {"Name": "no id"}])
        ids = await _async_resolve_music_queue(api, "user_1", "album", ALBUM_ID)

        self.assertEqual(ids, ["t1", "t2"])
        method, path = api._request.call_args[0]
        params = api._request.call_args[1]["params"]
        self.assertEqual((method, path), ("GET", "/Items"))
        self.assertEqual(params["ParentId"], ALBUM_ID)
        self.assertEqual(params["IncludeItemTypes"], "Audio")
        self.assertEqual(params["SortBy"], "ParentIndexNumber,IndexNumber,SortName")
        self.assertEqual(params["Limit"], MUSIC_QUEUE_LIMIT)
        self.assertNotIn("ArtistIds", params)

    async def test_artist_queries_by_artist_id_album_by_album(self):
        api = self._api([{"Id": "a1"}])
        await _async_resolve_music_queue(api, "user_1", "artist", ALBUM_ID)

        params = api._request.call_args[1]["params"]
        self.assertEqual(params["ArtistIds"], ALBUM_ID)
        self.assertNotIn("ParentId", params)
        self.assertTrue(params["SortBy"].startswith("Album,"))

    async def test_playlist_keeps_playlist_order(self):
        api = self._api([{"Id": "p1"}])
        await _async_resolve_music_queue(api, "user_1", "playlist", ALBUM_ID)

        params = api._request.call_args[1]["params"]
        self.assertEqual(params["ParentId"], ALBUM_ID)
        self.assertNotIn("SortBy", params)

    async def test_api_error_returns_empty_list(self):
        api = MagicMock()
        api._request = AsyncMock(side_effect=RuntimeError("boom"))
        self.assertEqual(await _async_resolve_music_queue(api, "u", "album", ALBUM_ID), [])

    async def test_unexpected_payload_returns_empty_list(self):
        api = MagicMock()
        api._request = AsyncMock(return_value=None)
        self.assertEqual(await _async_resolve_music_queue(api, "u", "album", ALBUM_ID), [])


class TestSearchMediaChildren(unittest.TestCase):
    def setUp(self):
        self.album = SimpleNamespace(media_class="album", title="A")
        self.track = SimpleNamespace(media_class="track", title="T")
        self.result = SimpleNamespace(children=[self.album, self.track])

    def test_returns_a_list_not_the_browse_node(self):
        children = _search_media_children(self.result, SimpleNamespace(media_filter_classes=None))
        self.assertIsInstance(children, list)
        self.assertEqual(children, [self.album, self.track])

    def test_applies_media_filter_classes(self):
        query = SimpleNamespace(media_filter_classes=["album"])
        self.assertEqual(_search_media_children(self.result, query), [self.album])

    def test_handles_missing_children(self):
        self.assertEqual(_search_media_children(SimpleNamespace(children=None), None), [])
        self.assertEqual(_search_media_children(None, None), [])


class TestMusicBrowsePlayable(unittest.IsolatedAsyncioTestCase):
    def _coordinator(self, api):
        coordinator = MagicMock()
        coordinator._api = api
        coordinator.entry.data = {"user_id": "user_1"}
        return coordinator

    async def test_albums_and_album_node_are_playable(self):
        api = MagicMock()
        api.get_library_items = AsyncMock(return_value=[{"Id": ALBUM_ID, "Name": "Album", "AlbumArtist": "Band"}])
        with patch.object(browse_media, "BrowseMedia", FakeBrowseMedia):
            listing = await browse_media._build_albums_list(self._coordinator(api), "entry_1")

        self.assertEqual(len(listing.children), 1)
        self.assertTrue(listing.children[0].can_play)
        self.assertTrue(listing.children[0].can_expand)

    async def test_artists_are_playable(self):
        api = MagicMock()
        api._request = AsyncMock(return_value={"Items": [{"Id": ALBUM_ID, "Name": "Band"}]})
        with patch.object(browse_media, "BrowseMedia", FakeBrowseMedia):
            listing = await browse_media._build_artists_list(self._coordinator(api), "entry_1")

        self.assertEqual(len(listing.children), 1)
        self.assertTrue(all(child.can_play for child in listing.children))


class TestGetMusicItemsWebsocket(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.hass = MagicMock()
        self.connection = MagicMock()

        self.api = MagicMock()
        self.api.search_music = AsyncMock(return_value=[{"Id": "x1"}, {"Id": "x2"}])

        self.coordinator = MagicMock()
        self.coordinator._api = self.api
        self.coordinator.entry.data = {"user_id": "user_1", "libraries": ["lib_music"]}
        self.coordinator._async_transform_item = AsyncMock(side_effect=lambda item: {"id": item["Id"]})

        entry = MagicMock()
        entry.domain = "jellyha"
        entry.runtime_data.library = self.coordinator
        self.hass.config_entries.async_get_entry.return_value = entry

    def _msg(self, music_type):
        # The mocked websocket_command decorator skips the schema, so pass defaults explicitly.
        return {"id": 7, "type": "jellyha/get_music_items", "config_entry_id": "entry_1",
                "music_type": music_type, "limit": 2000}

    async def test_maps_music_type_and_returns_transformed_items(self):
        for music_type, search_type in (("albums", "album"), ("artists", "artist"), ("songs", "track")):
            self.connection.reset_mock()
            await websocket_get_music_items(self.hass, self.connection, self._msg(music_type))

            kwargs = self.api.search_music.call_args.kwargs
            self.assertEqual(kwargs["search_type"], search_type)
            self.assertEqual(kwargs["sort_by"], "SortName")
            self.assertEqual(kwargs["library_ids"], ["lib_music"])
            self.connection.send_result.assert_called_once_with(7, {"items": [{"id": "x1"}, {"id": "x2"}]})

    async def test_playlists_skip_video_playlists_and_ignore_library_filter(self):
        self.api.get_library_items = AsyncMock(return_value=[
            {"Id": "pl_audio", "Type": "Playlist", "MediaType": "Audio"},
            {"Id": "pl_video", "Type": "Playlist", "MediaType": "Video"},
            {"Id": "pl_unknown", "Type": "Playlist"},
        ])
        await websocket_get_music_items(self.hass, self.connection, self._msg("playlists"))

        kwargs = self.api.get_library_items.call_args.kwargs
        self.assertEqual(kwargs["item_types"], ["Playlist"])
        self.assertEqual(kwargs["sort_by"], "SortName")
        self.assertNotIn("library_ids", kwargs)
        self.api.search_music.assert_not_called()
        self.connection.send_result.assert_called_once_with(7, {"items": [{"id": "pl_audio"}, {"id": "pl_unknown"}]})

    async def test_missing_user_id_is_an_error(self):
        self.coordinator.entry.data = {}
        await websocket_get_music_items(self.hass, self.connection, self._msg("albums"))
        self.connection.send_error.assert_called_once()
        self.connection.send_result.assert_not_called()

    async def test_api_failure_is_reported(self):
        self.api.search_music = AsyncMock(side_effect=RuntimeError("down"))
        await websocket_get_music_items(self.hass, self.connection, self._msg("songs"))
        self.connection.send_error.assert_called_once()


if __name__ == "__main__":
    unittest.main()
