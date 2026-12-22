import { api, type CalendarEvent } from '#lib/api.ts';
import { academicYear, today } from '#lib/dates.ts';
import type { PageLoad } from './$types';

/** The month in the address, or this month when it is missing or wrong. */
function readMonth(text: string | null): Temporal.PlainYearMonth {
	try {
		if (text) return Temporal.PlainYearMonth.from(text);
	} catch {
		// Falls through to this month.
	}
	return today().toPlainYearMonth();
}

export const load: PageLoad = async ({ parent, url, fetch, depends }) => {
	depends('app:events');
	const month = readMonth(url.searchParams.get('month'));
	const all = url.searchParams.get('scope') === 'all';
	const { me } = await parent();

	// The whole academic year fills the strip. The grid can reach a few days outside it.
	const year = academicYear(month);
	const from = Temporal.PlainDate.from({ year, month: 7, day: 1 }).subtract({ days: 6 });
	const to = Temporal.PlainDate.from({ year: year + 1, month: 6, day: 30 }).add({ days: 6 });
	const scope = all ? 'all' : me.is_hod ? 'department' : 'mine';
	const events = await api<CalendarEvent[]>(`/calendar?from=${from}&to=${to}&scope=${scope}`, {
		fetch
	});
	return { month: month.toString(), all, year, events };
};
