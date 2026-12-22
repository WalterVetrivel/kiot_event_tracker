/** Event dates have no time or time zone, so they are plain dates and can never shift by a day. */

const INDIA = 'Asia/Kolkata';

/** Chrome and Edge have Temporal. Other browsers load a small copy of it. */
export async function loadTemporal(): Promise<void> {
	if ('Temporal' in globalThis) return;
	const { Temporal } = await import('temporal-polyfill');
	Object.assign(globalThis, { Temporal });
}

export const today = () => Temporal.Now.plainDateISO(INDIA);

export const academicYear = (day: { year: number; month: number }) =>
	day.month >= 7 ? day.year : day.year - 1;

export const academicYearName = (year: number) => `${year}–${String(year + 1).slice(2)}`;

/** The first and last days of the periods that people ask about. Odd semesters run from July to
 * December, and even ones from January to June. */
export function periods(): Record<'semester' | 'last_semester' | 'year' | 'last_year', [string, string]> {
	const { year, month } = today();
	const start = academicYear({ year, month });
	const odd = (of: number): [string, string] => [`${of}-07-01`, `${of}-12-31`];
	const even = (of: number): [string, string] => [`${of}-01-01`, `${of}-06-30`];
	return {
		semester: month >= 7 ? odd(year) : even(year),
		last_semester: month >= 7 ? even(year) : odd(year - 1),
		year: [`${start}-07-01`, `${start + 1}-06-30`],
		last_year: [`${start - 1}-07-01`, `${start}-06-30`]
	};
}

const monthName = (day: Temporal.PlainDate, month: 'short' | 'long' = 'short') =>
	day.toLocaleString('en-GB', { month });

export const shortMonth = (day: string) => monthName(Temporal.PlainDate.from(day));

/** 5 Feb 2027, 5–6 Feb 2027, or 31 Jan – 2 Feb 2027 */
export function dateRange(start: string, end: string): string {
	const first = Temporal.PlainDate.from(start);
	const last = Temporal.PlainDate.from(end);
	const lastText = `${last.day} ${monthName(last)} ${last.year}`;
	if (first.equals(last)) return lastText;
	if (first.year !== last.year) {
		return `${first.day} ${monthName(first)} ${first.year} – ${lastText}`;
	}
	if (first.month !== last.month) return `${first.day} ${monthName(first)} – ${lastText}`;
	return `${first.day}–${lastText}`;
}

/** A recorded time, which the server sends in UTC, shown in India time. */
export function moment(at: string): string {
	return Temporal.Instant.from(at).toLocaleString('en-IN', {
		timeZone: INDIA,
		day: 'numeric',
		month: 'short',
		year: 'numeric',
		hour: 'numeric',
		minute: '2-digit'
	});
}
