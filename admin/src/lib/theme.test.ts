import { afterEach, describe, expect, it, vi } from 'vitest';
import { THEME_STORAGE_KEY, readStoredTheme } from './theme.svelte';

describe('readStoredTheme', () => {
	afterEach(() => {
		vi.unstubAllGlobals();
	});

	it('defaults to dark when localStorage is unavailable', () => {
		vi.stubGlobal('localStorage', undefined);
		expect(readStoredTheme()).toBe('dark');
	});

	it('reads light when stored', () => {
		const store = new Map<string, string>();
		vi.stubGlobal('localStorage', {
			getItem: (key: string) => store.get(key) ?? null,
			setItem: (key: string, value: string) => {
				store.set(key, value);
			},
			removeItem: (key: string) => {
				store.delete(key);
			}
		});
		store.set(THEME_STORAGE_KEY, 'light');
		expect(readStoredTheme()).toBe('light');
	});

	it('treats unknown values as dark', () => {
		const store = new Map<string, string>([[THEME_STORAGE_KEY, 'purple']]);
		vi.stubGlobal('localStorage', {
			getItem: (key: string) => store.get(key) ?? null,
			setItem: () => undefined,
			removeItem: () => undefined
		});
		expect(readStoredTheme()).toBe('dark');
	});
});
