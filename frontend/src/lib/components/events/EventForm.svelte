<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import Plus from '@lucide/svelte/icons/plus';
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import Send from '@lucide/svelte/icons/send';
	import X from '@lucide/svelte/icons/x';
	import { untrack } from 'svelte';
	import { api, type EventDetails, type Me, type Proposal } from '#lib/api.ts';
	import type { Lists } from '#lib/lists.ts';
	import { Submission, focusFirstProblem } from '#lib/submission.svelte.ts';
	import Button from '../Button.svelte';
	import Field from '../Field.svelte';
	import MultiSelect from '../MultiSelect.svelte';

	interface Props {
		/** Left out when adding a new event. */
		event?: EventDetails;
		/** The start date of a new event, when it is already known. */
		day?: string;
		/** A new event that the assistant prepared. Saving it approves that card. */
		prepared?: Proposal;
		me: Me;
		lists: Lists;
		onsaved: (message: string, event: EventDetails) => void;
		oncancel: () => void;
	}

	let { event, day = '', prepared, me, lists, onsaved, oncancel }: Props = $props();

	interface Values {
		title: string;
		start_date: string;
		end_date: string;
		department_ids: number[];
		club_ids: number[];
		category_id: number | null;
		venue: string;
	}

	const read = (from: EventDetails): Values => ({
		title: from.title,
		start_date: from.start_date,
		end_date: from.end_date,
		department_ids: from.departments.map((d) => d.id),
		club_ids: from.clubs.map((c) => c.id),
		category_id: from.category?.id ?? null,
		venue: from.venue ?? ''
	});

	const same = (a: unknown, b: unknown) => {
		const plain = (value: unknown) =>
			JSON.stringify(Array.isArray(value) ? value.toSorted((x, y) => x - y) : value);
		return plain(a) === plain(b);
	};

	// The event as it was when the person started typing.
	let base = $state(untrack(() => event));
	let start = $derived<Values>(
		base
			? read(base)
			: {
					title: '',
					start_date: day,
					end_date: '',
					department_ids: [me.department.id],
					club_ids: [],
					category_id: null,
					venue: '',
					...(prepared?.values as Partial<Values>)
				}
	);
	let values = $state(untrack(() => structuredClone(start)));
	const hostId = untrack(() => event?.host_department.id ?? me.department.id);
	const resending = $derived(event?.can.includes('resubmit') ?? false);

	const sending = new Submission();
	let form: HTMLFormElement;
	let mistakes = $state<Record<string, string>>({});
	const errors = $derived({ ...sending.fields, ...mistakes });

	function check(name: string): string {
		if (name === 'title' && values.title.trim().length < 3) {
			return 'Enter a title of at least 3 characters.';
		}
		if (name === 'start_date' && !values.start_date) return 'Choose a start date.';
		if (name === 'end_date' && values.end_date && values.end_date < values.start_date) {
			return 'The end date must be on or after the start date.';
		}
		return '';
	}

	/** After leaving a field, and again while its mistake is being fixed. */
	function recheck(name: string, onlyIfWrong = false) {
		if (onlyIfWrong && !errors[name]) return;
		delete sending.fields[name];
		const problem = check(name);
		if (problem) mistakes[name] = problem;
		else delete mistakes[name];
	}

	const changed = () =>
		Object.fromEntries(
			Object.entries({ ...values, end_date: values.end_date || values.start_date }).filter(
				([name, value]) => !same(value, start[name as keyof Values])
			)
		);

	async function save(submit: SubmitEvent) {
		submit.preventDefault();
		for (const name of ['title', 'start_date', 'end_date']) recheck(name);
		if (Object.keys(mistakes).length) return focusFirstProblem(form);

		let saved: EventDetails;
		const worked = await sending.run(async () => {
			if (!base) {
				const body = { ...values, end_date: values.end_date || values.start_date };
				const path = prepared ? `/proposals/${prepared.id}/approve` : '/events';
				saved = await api(path, { method: 'POST', body });
			} else {
				const body = { version: base.version, ...changed() };
				const path = `/events/${base.id}`;
				saved = resending
					? await api(`${path}/resubmit`, { method: 'POST', body })
					: await api(path, { method: 'PATCH', body });
			}
		});
		if (!worked) return focusFirstProblem(form);
		if (!base) onsaved(me.is_hod ? 'Event added and approved.' : 'Event sent to your HOD.', saved!);
		else onsaved(resending ? 'Event sent to your HOD again.' : 'Changes saved.', saved!);
	}

	/** Keeps what this person changed, and takes everything else from the latest event. */
	function loadLatest() {
		const current = sending.conflict;
		if (!current) return;
		const mine = Object.keys(values).filter(
			(name) => !same(values[name as keyof Values], start[name as keyof Values])
		);
		const latest = read(current);
		const kept = Object.fromEntries(mine.map((name) => [name, values[name as keyof Values]]));
		base = current;
		values = { ...latest, ...kept };
		sending.conflict = undefined;
		sending.problem = 'This is the latest event, with your changes on top. Check it, then save.';
	}
</script>

<form class="form" bind:this={form} onsubmit={save} novalidate>
	{#if sending.problem}
		<div class="notice" role="alert">
			<p class="problem">{sending.problem}</p>
			{#if sending.conflict}
				<p>What you typed is still here.</p>
				<Button icon={RefreshCw} motion="turn" onclick={loadLatest}>Load the latest event</Button>
			{/if}
		</div>
	{/if}
	{#if resending && event?.return_reason}
		<p><strong>Your HOD asked for a change:</strong> {event.return_reason}</p>
	{/if}

	<Field label="Title" error={errors.title}>
		{#snippet control(props)}
			<input
				{...props}
				class="input"
				name="title"
				maxlength="200"
				required
				autocomplete="off"
				bind:value={values.title}
				onblur={() => values.title && recheck('title')}
				oninput={() => recheck('title', true)}
			/>
		{/snippet}
	</Field>
	<div class="pair">
		<Field label="Start date" error={errors.start_date}>
			{#snippet control(props)}
				<input
					{...props}
					class="input"
					type="date"
					name="start_date"
					min="2000-01-01"
					max="2100-12-31"
					required
					bind:value={values.start_date}
					onblur={() => values.start_date && recheck('start_date')}
					oninput={() => recheck('start_date', true)}
				/>
			{/snippet}
		</Field>
		<Field label="End date" optional={!event} error={errors.end_date} hint={event ? '' : 'Leave empty for one day.'}>
			{#snippet control(props)}
				<input
					{...props}
					class="input"
					type="date"
					name="end_date"
					min={values.start_date || '2000-01-01'}
					max="2100-12-31"
					bind:value={values.end_date}
					onblur={() => recheck('end_date')}
					oninput={() => recheck('end_date', true)}
				/>
			{/snippet}
		</Field>
	</div>
	<MultiSelect
		label="Departments"
		options={lists.departments.map((d) => ({ id: d.id, name: d.name, hint: d.full_name }))}
		locked={hostId}
		lockedText="host"
		error={errors.department_ids}
		bind:chosen={values.department_ids}
	/>
	<MultiSelect
		label="Clubs"
		optional
		placeholder="Choose clubs"
		options={lists.clubs}
		error={errors.club_ids}
		bind:chosen={values.club_ids}
	/>
	{#if event || prepared}
		<div class="pair">
			<Field label="Category" optional error={errors.category_id}>
				{#snippet control(props)}
					<select {...props} class="input" name="category" bind:value={values.category_id}>
						<option value={null}>Not set</option>
						{#each lists.categories as category (category.id)}
							<option value={category.id}>{category.name}</option>
						{/each}
					</select>
				{/snippet}
			</Field>
			<Field label="Venue" optional error={errors.venue}>
				{#snippet control(props)}
					<input
						{...props}
						class="input"
						name="venue"
						maxlength="200"
						autocomplete="off"
						bind:value={values.venue}
					/>
				{/snippet}
			</Field>
		</div>
	{/if}
	{#if !event}
		<p class="hint">
			{#if !prepared}You can add the category and venue later, by editing the event.{/if}
			{me.is_hod
				? 'It is approved at once, and you choose its team next.'
				: 'Your HOD will approve it and choose the in-charge.'}
		</p>
	{/if}

	<div class="form-actions">
		<Button icon={X} motion="turn" variant="quiet" onclick={oncancel}>Cancel</Button>
		<Button
			type="submit"
			variant="main"
			icon={!event ? (me.is_hod ? Plus : Send) : resending ? Send : Check}
			motion={!event && me.is_hod ? 'turn' : !event || resending ? 'forward' : 'grow'}
			progress={sending.working ? 'working' : 'idle'}
			workingText={(!event && !me.is_hod) || resending ? 'Sending' : 'Saving'}
		>
			{#if !event}{me.is_hod ? 'Add event' : 'Send for approval'}
			{:else}{resending ? 'Send again to HOD' : 'Save changes'}{/if}
		</Button>
	</div>
</form>

<style>
	.notice {
		display: grid;
		gap: 0.5rem;
		justify-items: start;
		padding: 0.75rem 1rem;
		border: 1px solid var(--alert);
		border-radius: 10px;
	}
</style>
