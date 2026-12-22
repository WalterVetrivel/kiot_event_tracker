import type { Proposal } from './api.ts';

/** The "Add event" form, which the top bar, the home screen, the calendar and the assistant can
 * open. */
class Adding {
	open = $state(false);
	/** The start date to fill in, as YYYY-MM-DD. */
	day = $state('');
	/** The details that the assistant prepared, to change before they are approved. */
	prepared = $state.raw<Proposal>();

	show(day = '', prepared?: Proposal) {
		this.day = day;
		this.prepared = prepared;
		this.open = true;
	}
}

export const adding = new Adding();
