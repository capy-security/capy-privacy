/** Tailwind-aligned viewport → page size for card grids. */
export function itemsPerPageForWidth(width: number): number {
	if (width >= 1536) return 24; // 2xl — 3×8 or denser
	if (width >= 1024) return 18; // lg — 3×6
	if (width >= 768) return 12; // md — 2×6
	return 6; // mobile — 1×6
}
