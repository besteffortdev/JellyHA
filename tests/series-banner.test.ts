import { describe, it, expect } from 'vitest';
import { localize } from '../src/shared/localize';
import { JellyHALibraryCardConfig } from '../src/shared/types';

describe('Library card series title banner option', () => {
    it('is on unless show_series_banner is false', () => {
        const base: JellyHALibraryCardConfig = { type: 'custom:jellyha-library-card', entity: 'sensor.jellyha_library', media_type: 'next_up' };
        const shown = (config: JellyHALibraryCardConfig) => config.show_series_banner !== false;

        expect(shown(base)).toBe(true);
        expect(shown({ ...base, show_series_banner: true })).toBe(true);
        expect(shown({ ...base, show_series_banner: false })).toBe(false);
    });

    it('has an English editor label', () => {
        expect(localize('en', 'editor.show_series_banner')).toBe('Show Series Title Banner');
    });
});
