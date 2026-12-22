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
