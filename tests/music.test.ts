import { describe, it, expect } from 'vitest';
import { musicItemType, musicLabel, matchesMusicSearch, musicTypeOptions, MUSIC_TYPES } from '../src/shared/music';
import { localize } from '../src/shared/localize';
import { MediaItem } from '../src/shared/types';

const album: MediaItem = { id: 'a1', name: 'Discovery', type: 'MusicAlbum', artist_name: 'Daft Punk' } as MediaItem;
const song: MediaItem = { id: 's1', name: 'One More Time', type: 'Audio', artist_name: 'Daft Punk', album: 'Discovery' } as MediaItem;
const artist: MediaItem = { id: 'r1', name: 'Daft Punk', type: 'MusicArtist' } as MediaItem;
const movie: MediaItem = { id: 'm1', name: 'Tron', type: 'Movie' } as MediaItem;
const playlist: MediaItem = { id: 'p1', name: 'Workout', type: 'Playlist' } as MediaItem;

describe('Library card music mode', () => {
    it('maps music_type to the Jellyfin item type, defaulting to albums', () => {
        expect(musicItemType(undefined)).toBe('MusicAlbum');
        expect(musicItemType('albums')).toBe('MusicAlbum');
        expect(musicItemType('artists')).toBe('MusicArtist');
        expect(musicItemType('songs')).toBe('Audio');
        expect(musicItemType('playlists')).toBe('Playlist');
    });

    it('offers all music types in the dropdown by default', () => {
        expect(musicTypeOptions(undefined)).toEqual(MUSIC_TYPES);
        expect(MUSIC_TYPES).toEqual(['albums', 'artists', 'songs', 'playlists']);
    });

    it('keeps the configured dropdown order and drops unknown or repeated types', () => {
        expect(musicTypeOptions(['playlists', 'albums', 'songs'])).toEqual(['playlists', 'albums', 'songs']);
        expect(musicTypeOptions(['songs', 'videos', 'songs', 'albums'])).toEqual(['songs', 'albums']);
        expect(musicTypeOptions([])).toEqual([]);
    });

    it('labels music items and leaves video items alone', () => {
        expect(musicLabel(album)).toBe('Album');
        expect(musicLabel(artist)).toBe('Artist');
        expect(musicLabel(song)).toBe('Song');
        expect(musicLabel(playlist)).toBe('Playlist');
        expect(musicLabel(movie)).toBeNull();
    });

    it('searches by name, artist and album, ignoring case', () => {
        expect(matchesMusicSearch(song, 'one more')).toBe(true);
        expect(matchesMusicSearch(song, 'daft')).toBe(true);
        expect(matchesMusicSearch(song, 'discovery')).toBe(true);
        expect(matchesMusicSearch(artist, 'punk')).toBe(true);
        expect(matchesMusicSearch(album, 'homework')).toBe(false);
    });

    it('has English editor strings for the music options', () => {
        for (const key of ['editor.media_type_music', 'editor.music_type', 'editor.music_type_albums', 'editor.music_type_artists', 'editor.music_type_songs', 'editor.music_type_playlists']) {
            const text = localize('en', key);
            expect(text).toBeTruthy();
            expect(text).not.toBe(key);
        }
    });
});
