import { MediaItem, JellyHALibraryCardConfig } from './types';

export type MusicType = NonNullable<JellyHALibraryCardConfig['music_type']>;

/** Jellyfin item type shown for each music_type option of the library card. */
export function musicItemType(musicType: MusicType | undefined): string {
  switch (musicType) {
    case 'artists':
      return 'MusicArtist';
    case 'songs':
      return 'Audio';
    default:
      return 'MusicAlbum';
  }
}

/** Badge label for music items (Album / Artist / Song), or null for video items. */
export function musicLabel(item: MediaItem): 'Album' | 'Artist' | 'Song' | null {
  switch (item.type) {
    case 'MusicAlbum':
      return 'Album';
    case 'MusicArtist':
      return 'Artist';
    case 'Audio':
      return 'Song';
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
