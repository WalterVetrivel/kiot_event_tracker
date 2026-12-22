import type { CalendarEvent } from './api.ts';

export const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

/** The part of an event that falls in one week. */
export interface Bar {
	event: CalendarEvent;
	/** 1 for Monday to 7 for Sunday */
	column: number;
	days: number;
	/** Bars in different lanes never cover each other. */
	lane: number;
	continued: boolean;
	continues: boolean;
	/** An earlier week on show already has this event, so it is not announced twice. */
	repeated: boolean;
}

export interface Week {
	days: { date: string; number: number; inMonth: boolean }[];
	bars: Bar[];
	lanes: number;
}

export function touchesMonth(event: CalendarEvent, month: Temporal.PlainYearMonth): boolean {
	const key = month.toString();
	return event.start_date.slice(0, 7) <= key && event.end_date.slice(0, 7) >= key;
}

/** Whole weeks from Monday to Sunday that cover the month. */
export function monthWeeks(month: Temporal.PlainYearMonth, events: CalendarEvent[]): Week[] {
	const first = month.toPlainDate({ day: 1 });
	const lead = first.dayOfWeek - 1;
	const count = Math.ceil((lead + month.daysInMonth) / 7);
	const shown = new Set<number>();
	return Array.from({ length: count }, (_, week) => {
		const monday = first.add({ days: week * 7 - lead });
		return makeWeek(monday, month.month, events, shown);
	});
}

function makeWeek(
	monday: Temporal.PlainDate,
	month: number,
	events: CalendarEvent[],
	shown: Set<number>
): Week {
	const days = Array.from({ length: 7 }, (_, i) => {
		const day = monday.add({ days: i });
		return { date: day.toString(), number: day.day, inMonth: day.month === month };
	});
	const [start, end] = [days[0].date, days[6].date];
	const laneEnds: number[] = []; // The last column taken in each lane.
	const bars = events
		.filter((event) => event.start_date <= end && event.end_date >= start)
		.map((event): Bar => {
			const column = days.findIndex((day) => day.date >= event.start_date) + 1;
			const last = days.findLastIndex((day) => day.date <= event.end_date) + 1;
			let lane = laneEnds.findIndex((taken) => taken < column);
			if (lane === -1) lane = laneEnds.length;
			laneEnds[lane] = last;
			const repeated = shown.has(event.id);
			shown.add(event.id);
			return {
				event,
				column,
				days: last - column + 1,
				lane,
				continued: event.start_date < start,
				continues: event.end_date > end,
				repeated
			};
		});
	return { days, bars, lanes: laneEnds.length };
}
