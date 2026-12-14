/**
 * Portal color theme (dark / light), persisted in localStorage.
 *
 *   import { theme } from '$lib/theme.svelte';
 *   theme.set('light');
 */

export type Theme = 'dark' | 'light';

export const THEME_STORAGE_KEY = 'capy_admin_theme';

function normalizeTheme(value: string | null | undefined): Theme {
	return value === 'light' ? 'light' : 'dark';
}

export function readStoredTheme(): Theme {
	if (typeof localStorage === 'undefined') return 'dark';
	try {
		return normalizeTheme(localStorage.getItem(THEME_STORAGE_KEY));
	} catch {
		return 'dark';
	}
}

export function applyTheme(next: Theme) {
	if (typeof document === 'undefined') return;
	document.documentElement.dataset.theme = next;
}

function createThemeStore() {
	let current = $state<Theme>('dark');

	return {
		get current() {
			return current;
		},
		get isDark() {
			return current === 'dark';
		},
		get isLight() {
			return current === 'light';
		},
		/** Sync from storage (call once on app mount; app.html already applied for FOUC). */
		init() {
			current = readStoredTheme();
			applyTheme(current);
		},
		set(next: Theme) {
			current = next;
			try {
				if (typeof localStorage !== 'undefined') {
					localStorage.setItem(THEME_STORAGE_KEY, next);
				}
			} catch {
				/* ignore quota / private mode */
			}
			applyTheme(next);
		},
		toggle() {
			this.set(current === 'dark' ? 'light' : 'dark');
		}
	};
}

export const theme = createThemeStore();
