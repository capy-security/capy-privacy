/** Map JWT / API role numbers to display labels. */
export function getRoleName(role: number): string {
	const roleMap: Record<number, string> = {
		0: 'User',
		1: 'Admin',
		2: 'Super Admin'
	};
	return roleMap[role] || `Role ${role}`;
}

/** Highlight admin-tier roles in the profile menu. */
export function isAdminRole(role: number): boolean {
	return role === 1 || role === 2;
}
