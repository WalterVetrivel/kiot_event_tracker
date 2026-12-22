/** The "Add event" form, which the top bar, the home screen and the calendar can open. */
class Adding {
	open = $state(false);
	/** The start date to fill in, as YYYY-MM-DD. */
	day = $state('');

	show(day = '') {
		this.day = day;
		this.open = true;
	}
}

export const adding = new Adding();
