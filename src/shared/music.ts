import { MediaItem, JellyHALibraryCardConfig } from './types';

export type MusicType = NonNullable<JellyHALibraryCardConfig['music_type']>;

/** All music types, in the default order of the search bar's type dropdown. */
export const MUSIC_TYPES: MusicType[] = ['albums', 'artists', 'songs', 'playlists'];

/** Music types to offer in the type dropdown: the configured list (valid, de-duplicated) or all of them. */
export function musicTypeOptions(options: readonly string[] | undefined): MusicType[] {
  if (!Array.isArray(options)) return [...MUSIC_TYPES];
  const valid = options.filter((o): o is MusicType => (MUSIC_TYPES as string[]).includes(o));
  return Array.from(new Set(valid));
}

/** Jellyfin item type shown for each music_type option of the library card. */
export function musicItemType(musicType: MusicType | undefined): string {
  switch (musicType) {
    case 'artists':
      return 'MusicArtist';
    case 'songs':
      return 'Audio';
    case 'playlists':
      return 'Playlist';
    default:
      return 'MusicAlbum';
  }
}

/** Badge label for music items (Album / Artist / Song / Playlist), or null for video items. */
export function musicLabel(item: MediaItem): 'Album' | 'Artist' | 'Song' | 'Playlist' | null {
  switch (item.type) {
    case 'MusicAlbum':
      return 'Album';
    case 'MusicArtist':
      return 'Artist';
    case 'Audio':
      return 'Song';
    case 'Playlist':
      return 'Playlist';
    default:
      return null;
  }
}

/** True if a music item matches the search query by name, artist or album. */
export function matchesMusicSearch(item: MediaItem, query: string): boolean {
  const q = query.toLowerCase();
  return (
    item.name.toLowerCase().includes(q) ||
    (item.artist_name || '').toLowerCase().includes(q) ||
    (item.album || '').toLowerCase().includes(q)
  );
}
