import { describe, expect, it } from 'vitest';
import { getRoleName, isAdminRole } from './roles';

describe('getRoleName', () => {
	it('maps known roles', () => {
		expect(getRoleName(0)).toBe('User');
		expect(getRoleName(1)).toBe('Admin');
		expect(getRoleName(2)).toBe('Super Admin');
	});

	it('falls back for unknown roles', () => {
		expect(getRoleName(99)).toBe('Role 99');
	});
});

describe('isAdminRole', () => {
	it('treats admin tiers as admin', () => {
		expect(isAdminRole(0)).toBe(false);
		expect(isAdminRole(1)).toBe(true);
		expect(isAdminRole(2)).toBe(true);
	});
});
