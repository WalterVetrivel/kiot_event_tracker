import { academicYear, today } from './dates.ts';

/** The filters kept in the address, apart from the search words, sorting and whose events. */
export const FILTERS = ['year', 'faculty', 'department', 'club', 'category', 'missing'] as const;
export type FilterName = (typeof FILTERS)[number];

export interface Filters extends Record<FilterName, string> {
	q: string;
	sort: string;
	all: boolean;
}

/** The current academic year is chosen at first. "all" means every year. */
export function readFilters(url: URL): Filters {
	const get = (name: string) => url.searchParams.get(name) ?? '';
	return {
		q: get('q'),
		sort: get('sort') || 'nearest',
		all: get('scope') === 'all',
		year: get('year') || String(academicYear(today())),
		faculty: get('faculty'),
		department: get('department'),
		club: get('club'),
		category: get('category'),
		missing: get('missing')
	};
}

export function eventsQuery(
	filters: Filters,
	ownScope: 'mine' | 'department',
	more: Record<string, string>
): string {
	const query = new URLSearchParams({ scope: filters.all ? 'all' : ownScope, ...more });
	if (filters.year !== 'all') query.set('academic_year', filters.year);
	for (const name of ['q', 'sort', 'faculty', 'department', 'club', 'category', 'missing'] as const) {
		if (filters[name]) query.set(name, filters[name]);
	}
	return `/events?${query}`;
}

/** How many filters differ from the starting view. */
export function countActive(url: { searchParams: { get(name: string): string | null } }): number {
	return FILTERS.filter((name) => url.searchParams.get(name)).length;
}
