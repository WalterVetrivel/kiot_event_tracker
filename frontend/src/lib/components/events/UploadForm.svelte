<script lang="ts">
	import Upload from '@lucide/svelte/icons/upload';
	import X from '@lucide/svelte/icons/x';
	import { untrack } from 'svelte';
	import { api, type DocumentInfo, type EventDetails, type FileType } from '#lib/api.ts';
	import { Submission, focusFirstProblem } from '#lib/submission.svelte.ts';
	import { FILE_TYPES } from '#lib/wording.ts';
	import Button from '../Button.svelte';
	import Field from '../Field.svelte';

	interface Props {
		event: EventDetails;
		type: FileType;
		onsaved: (message: string, document: DocumentInfo) => void;
		oncancel: () => void;
	}

	let { event, type: startType, onsaved, oncancel }: Props = $props();

	const MAX_BYTES = 25 * 1024 * 1024;
	const sending = new Submission();
	let form: HTMLFormElement;
	let type = $state(untrack(() => startType));
	let files = $state<FileList>();
	let count = $state<number | null>(null);
	let mistakes = $state<Record<string, string>>({});
	const errors = $derived({ ...sending.fields, ...mistakes });

	async function save(submit: SubmitEvent) {
		submit.preventDefault();
		const file = files?.[0];
		mistakes = {};
		if (!file) mistakes.file = 'Choose a file.';
		else if (file.size > MAX_BYTES) mistakes.file = 'This file is over 25 MB. Choose a smaller one.';
		if (type === 'attendance' && (count === null || count < 0 || !Number.isInteger(count))) {
			mistakes.participant_count = 'Enter how many people attended.';
		}
		if (!file || Object.keys(mistakes).length) return focusFirstProblem(form);

		const body = new FormData();
		body.set('type', type);
		body.set('file', file);
		if (type === 'attendance') body.set('participant_count', String(count));
		let added: DocumentInfo;
		const worked = await sending.run(async () => {
			added = await api(`/events/${event.id}/documents`, { method: 'POST', body });
		});
		if (worked) onsaved('File added.', added!);
		else focusFirstProblem(form);
	}
</script>

<form class="form" bind:this={form} onsubmit={save} novalidate>
	{#if sending.problem && !Object.keys(sending.fields).length}
		<p class="problem" role="alert">{sending.problem}</p>
	{/if}
	<Field label="Type">
		{#snippet control(props)}
			<select {...props} class="input" name="type" bind:value={type}>
				{#each Object.entries(FILE_TYPES) as [value, label] (value)}
					<option {value}>{value === 'other' ? 'Other file' : label}</option>
				{/each}
			</select>
		{/snippet}
	</Field>
	<Field
		label="File"
		error={errors.file}
		hint="PDF, Word, Excel, PowerPoint, JPG or PNG, up to 25 MB."
	>
		{#snippet control(props)}
			<input
				{...props}
				class="input"
				type="file"
				name="file"
				accept=".pdf,.docx,.xlsx,.pptx,.jpg,.jpeg,.png"
				required
				bind:files
				onchange={() => delete mistakes.file}
			/>
		{/snippet}
	</Field>
	{#if type === 'attendance'}
		<Field label="Number of participants" error={errors.participant_count}>
			{#snippet control(props)}
				<input
					{...props}
					class="input"
					type="number"
					name="participant_count"
					min="0"
					max="100000"
					step="1"
					required
					bind:value={count}
					oninput={() => delete mistakes.participant_count}
				/>
			{/snippet}
		</Field>
	{/if}
	<div class="form-actions">
		<Button icon={X} motion="turn" variant="quiet" onclick={oncancel}>Cancel</Button>
		<Button
			type="submit"
			variant="main"
			icon={Upload}
			motion="up"
			progress={sending.working ? 'working' : 'idle'}
			workingText="Adding"
		>
			Add file
		</Button>
	</div>
</form>
