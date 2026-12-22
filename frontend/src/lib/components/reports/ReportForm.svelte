<script lang="ts">
	import ChevronDown from '@lucide/svelte/icons/chevron-down';
	import Play from '@lucide/svelte/icons/play';
	import X from '@lucide/svelte/icons/x';
	import { untrack } from 'svelte';
	import { api, type Conditions, type Report } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import { periods } from '#lib/dates.ts';
	import type { Lists } from '#lib/lists.ts';
	import { Submission, focusFirstProblem } from '#lib/submission.svelte.ts';
	import { FILE_TYPES, NEEDED, PERSON_TYPES } from '#lib/wording.ts';
	import Button from '../Button.svelte';
	import Field from '../Field.svelte';
	import MultiSelect from '../MultiSelect.svelte';

	interface Props {
		/** Left out when making a new report. */
		report?: Report;
		lists: Lists;
		onstarted: (report: Report) => void;
		oncancel: () => void;
	}

	let { report, lists, onstarted, oncancel }: Props = $props();

	const PERIODS = periods();
	const PERIOD_NAMES = {
		semester: 'This semester',
		last_semester: 'Last semester',
		year: 'This academic year',
		last_year: 'Last academic year'
	};
	type Period = keyof typeof PERIODS | 'any' | 'choose';

	const saved = untrack(() => report?.conditions);
	let question = $state(untrack(() => report?.question ?? ''));
	let wanted = $state({
		from: saved?.from ?? '',
		to: saved?.to ?? '',
		when: saved?.when ?? null,
		department_ids: saved?.department_ids ?? [],
		club_ids: saved?.club_ids ?? [],
		category_ids: saved?.category_ids ?? [],
		faculty_ids: saved?.faculty_ids ?? [],
		resource_person_type: saved?.resource_person_type ?? null,
		missing: saved?.missing ?? null,
		text_condition: saved?.text_condition ?? ''
	});
	let period = $state<Period>(startingPeriod());
	const more = untrack(
		() =>
			!!wanted.when ||
			!!wanted.missing ||
			[wanted.club_ids, wanted.category_ids, wanted.faculty_ids].some((ids) => ids.length)
	);

	const conditions = $derived<Conditions>({
		...wanted,
		from: wanted.from || null,
		to: wanted.to || null,
		text_condition: wanted.text_condition.trim() || null
	});

	const sending = new Submission();
	let form: HTMLFormElement;
	let nameProblem = $state('');
	let count = $state<number>();

	function startingPeriod(): Period {
		if (!saved?.from && !saved?.to) return 'any';
		const known = Object.entries(PERIODS).find(
			([, [from, to]]) => from === saved.from && to === saved.to
		);
		return (known?.[0] as Period) ?? 'choose';
	}

	function choosePeriod() {
		if (period === 'choose') return;
		[wanted.from, wanted.to] = period === 'any' ? ['', ''] : PERIODS[period];
	}

	// Counts again a moment after the last change.
	$effect(() => {
		const body = $state.snapshot(conditions);
		const stop = new AbortController();
		const timer = setTimeout(async () => {
			try {
				count = (
					await api<{ events: number }>('/reports/count', {
						method: 'POST',
						body,
						signal: stop.signal
					})
				).events;
			} catch {
				// The report itself still works without the count.
				if (!stop.signal.aborted) count = undefined;
			}
		}, 250);
		return () => {
			clearTimeout(timer);
			stop.abort();
		};
	});

	async function run(submit: SubmitEvent) {
		submit.preventDefault();
		if (question.trim().length < 3) {
			nameProblem = 'Enter a name of at least 3 characters.';
			return focusFirstProblem(form);
		}
		let started: Report;
		const worked = await sending.run(async () => {
			started =
				report ??
				(await api<Report>('/reports', { method: 'POST', body: { question, conditions } }));
			started = await api<Report>(`/reports/${started.id}/run`, {
				method: 'POST',
				body: { conditions }
			});
		});
		if (worked) onstarted(started!);
		else focusFirstProblem(form);
	}
</script>

<form class="form" bind:this={form} onsubmit={run} novalidate>
	{#if sending.problem}<p class="problem" role="alert">{sending.problem}</p>{/if}
	{#if !report}
		<Field label="Report name" error={nameProblem || sending.fields.question}>
			{#snippet control(props)}
				<input
					{...props}
					class="input"
					maxlength="300"
					required
					autocomplete="off"
					placeholder="Industry resource persons last semester"
					bind:value={question}
					oninput={() => (nameProblem = '')}
				/>
			{/snippet}
		</Field>
	{/if}
	<div class="pair">
		<Field label="Event dates">
			{#snippet control(props)}
				<select {...props} class="input" bind:value={period} onchange={choosePeriod}>
					<option value="any">Any date</option>
					{#each Object.entries(PERIOD_NAMES) as [value, name] (value)}
						<option {value}>{name}</option>
					{/each}
					<option value="choose">Choose dates</option>
				</select>
			{/snippet}
		</Field>
		<Field label="Resource person">
			{#snippet control(props)}
				<select {...props} class="input" bind:value={wanted.resource_person_type}>
					<option value={null}>Any or none</option>
					{#each Object.entries(PERSON_TYPES) as [value, name] (value)}
						<option {value}>{name}</option>
					{/each}
				</select>
			{/snippet}
		</Field>
	</div>
	{#if period === 'choose'}
		<div class="pair">
			<Field label="From" optional error={sending.fields.from}>
				{#snippet control(props)}
					<input {...props} class="input" type="date" bind:value={wanted.from} />
				{/snippet}
			</Field>
			<Field
				label="To"
				optional
				error={wanted.to && wanted.to < wanted.from
					? 'The last date must be on or after the first date.'
					: sending.fields.to}
			>
				{#snippet control(props)}
					<input {...props} class="input" type="date" min={wanted.from} bind:value={wanted.to} />
				{/snippet}
			</Field>
		</div>
	{/if}
	<MultiSelect
		label="Departments"
		placeholder="All departments"
		options={lists.departments.map((d) => ({ id: d.id, name: d.name, hint: d.full_name }))}
		bind:chosen={wanted.department_ids}
	/>
	<Field
		label="Something written in the files"
		hint="The assistant reads the files of each matching event and quotes the words it found."
	>
		{#snippet control(props)}
			<input
				{...props}
				class="input"
				maxlength="300"
				autocomplete="off"
				placeholder="Participants asked for a longer session"
				bind:value={wanted.text_condition}
			/>
		{/snippet}
	</Field>
	<details open={more}>
		<summary><ChevronDown /> More conditions</summary>
		<div class="form">
			<div class="pair">
				<Field label="Completed or upcoming">
					{#snippet control(props)}
						<select {...props} class="input" bind:value={wanted.when}>
							<option value={null}>Both</option>
							<option value="past">Completed</option>
							<option value="upcoming">Upcoming</option>
						</select>
					{/snippet}
				</Field>
				<Field label="Missing files">
					{#snippet control(props)}
						<select {...props} class="input" bind:value={wanted.missing}>
							<option value={null}>Missing or not</option>
							<option value="any">Something missing</option>
							{#each NEEDED as type (type)}
								<option value={type}>{FILE_TYPES[type]} missing</option>
							{/each}
						</select>
					{/snippet}
				</Field>
			</div>
			<MultiSelect
				label="Clubs"
				placeholder="All clubs"
				options={lists.clubs}
				bind:chosen={wanted.club_ids}
			/>
			<MultiSelect
				label="Categories"
				placeholder="All categories"
				options={lists.categories}
				bind:chosen={wanted.category_ids}
			/>
			<MultiSelect
				label="Faculty"
				placeholder="All faculty"
				options={lists.faculty.map((f) => ({ id: f.id, name: f.name, group: f.department.name }))}
				bind:chosen={wanted.faculty_ids}
			/>
		</div>
	</details>

	<p class="count" role="status">
		{#if count !== undefined}
			{#if conditions.text_condition}
				The files of <strong>{count} {count === 1 ? 'event' : 'events'}</strong> will be read, with one
				question to the assistant for each.
				{#if count > 10 && assistant.status?.mode !== 'ollama'}
					Groq’s free plan answers about 10 a minute.
				{/if}
			{:else}
				<strong>{count} {count === 1 ? 'event matches' : 'events match'}</strong>
			{/if}
		{/if}
	</p>
	<div class="form-actions">
		<Button icon={X} motion="turn" variant="quiet" onclick={oncancel}>Cancel</Button>
		<Button
			type="submit"
			icon={Play}
			motion="forward"
			variant="main"
			progress={sending.working ? 'working' : 'idle'}
			workingText="Starting"
		>
			Run report
		</Button>
	</div>
</form>

<style>
	summary {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		min-block-size: 44px;
		color: var(--link);
		font-weight: 700;
		cursor: pointer;

		&::-webkit-details-marker {
			display: none;
		}

		& :global(svg) {
			inline-size: 1.25rem;
			block-size: 1.25rem;
		}
	}

	details[open] summary :global(svg) {
		rotate: 180deg;
	}

	details .form {
		padding-block-start: 0.75rem;
	}

	.count {
		min-block-size: 1.5em;
	}

	@media (prefers-reduced-motion: no-preference) {
		summary :global(svg) {
			transition: rotate 200ms ease-out;
		}
	}
</style>
