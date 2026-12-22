<script lang="ts">
	import Undo2 from '@lucide/svelte/icons/undo-2';
	import X from '@lucide/svelte/icons/x';
	import { untrack } from 'svelte';
	import { api, type EventDetails } from '#lib/api.ts';
	import { Submission, focusFirstProblem } from '#lib/submission.svelte.ts';
	import Button from '../Button.svelte';
	import Field from '../Field.svelte';

	interface Props {
		event: EventDetails;
		onsaved: (message: string) => void;
		oncancel: () => void;
	}

	let { event, onsaved, oncancel }: Props = $props();

	const sending = new Submission();
	const version = untrack(() => event.version);
	let form: HTMLFormElement;
	let reason = $state('');
	let mistake = $state('');

	async function save(submit: SubmitEvent) {
		submit.preventDefault();
		mistake = reason.trim().length < 3 ? 'Say what needs to change.' : '';
		if (mistake) return focusFirstProblem(form);
		const body = { version, reason };
		if (await sending.run(() => api(`/events/${event.id}/return`, { method: 'POST', body }))) {
			onsaved('Event sent back.');
		}
	}
</script>

<form class="form" bind:this={form} onsubmit={save} novalidate>
	{#if sending.problem}<p class="problem" role="alert">{sending.problem}</p>{/if}
	<Field
		label="What should {event.created_by.name} change?"
		error={mistake || sending.fields.reason}
	>
		{#snippet control(props)}
			<textarea
				{...props}
				class="input"
				name="reason"
				maxlength="1000"
				required
				bind:value={reason}
				oninput={() => (mistake = '')}
			></textarea>
		{/snippet}
	</Field>
	<div class="form-actions">
		<Button icon={X} motion="turn" variant="quiet" onclick={oncancel}>Cancel</Button>
		<Button
			type="submit"
			icon={Undo2}
			motion="back"
			variant="alert"
			progress={sending.working ? 'working' : 'idle'}
			workingText="Sending back"
		>
			Send back
		</Button>
	</div>
</form>
