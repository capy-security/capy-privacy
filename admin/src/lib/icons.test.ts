import { describe, expect, it } from 'vitest';
import { getIcon } from './icons';

describe('getIcon', () => {
	it('returns a path for known icons', () => {
		expect(getIcon('home')).toContain('M3');
		expect(getIcon('menu').length).toBeGreaterThan(0);
	});
});
