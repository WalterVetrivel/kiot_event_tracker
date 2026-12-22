import { tick } from 'svelte';
import { ApiError, messageOf } from './api.ts';

/** One form being sent: whether it is working, and what the server did not accept. */
export class Submission {
	working = $state(false);
	problem = $state('');
	fields = $state<Record<string, string>>({});
	conflict = $state<ApiError['current']>();

	/** Returns whether it worked. Problems stay on the form until it is sent again. */
	async run(work: () => Promise<unknown>): Promise<boolean> {
		if (this.working) return false;
		this.working = true;
		this.problem = '';
		this.fields = {};
		this.conflict = undefined;
		try {
			await work();
			return true;
		} catch (error) {
			this.problem = messageOf(error);
			if (error instanceof ApiError) {
				this.fields = error.fields;
				this.conflict = error.current;
			}
			return false;
		} finally {
			this.working = false;
		}
	}
}

/** Moves to the first field that needs attention, so its message is read out. */
export async function focusFirstProblem(form: HTMLElement): Promise<void> {
	await tick();
	form
		.querySelector<HTMLElement>('[aria-invalid="true"], [data-invalid] input:not(:disabled)')
		?.focus();
}
