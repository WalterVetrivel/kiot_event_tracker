<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import Undo2 from '@lucide/svelte/icons/undo-2';
	import UserCheck from '@lucide/svelte/icons/user-check';
	import Users from '@lucide/svelte/icons/users';
	import X from '@lucide/svelte/icons/x';
	import { onMount, tick, untrack } from 'svelte';
	import { api, messageOf, type EventDetails, type Faculty } from '#lib/api.ts';
	import { academicYearName, dateRange } from '#lib/dates.ts';
	import { Submission } from '#lib/submission.svelte.ts';
	import Button from '../Button.svelte';

	interface Props {
		event: EventDetails;
		/** Reviewing also approves the event or sends it back. */
		review?: boolean;
		onsaved: (message: string) => void;
		oncancel: () => void;
		onreturn?: () => void;
		onconflict: () => void;
	}

	let { event, review = false, onsaved, oncancel, onreturn, onconflict }: Props = $props();

	let faculty = $state<Faculty[]>([]);
	let listProblem = $state('');
	let inCharge = $state(untrack(() => event.team.in_charge?.id ?? null));
	let members = $state(untrack(() => event.team.members.map((member) => member.id)));
	let version = untrack(() => event.version);
	let needsInCharge = $state(false);

	const sending = new Submission();
	const choosesInCharge = $derived(review || event.can.includes('set_in_charge'));
	const hosts = $derived(new Set(event.departments.map((d) => d.id)));
	const offered = $derived(
		choosesInCharge ? faculty : faculty.filter((person) => person.id !== inCharge)
	);
	const near = $derived(offered.filter((person) => hosts.has(person.department.id)));
	const others = $derived(offered.filter((person) => !hosts.has(person.department.id)));
	const chosen = (person: Faculty) => person.id === inCharge || members.includes(person.id);

	onMount(async () => {
		try {
			faculty = await api<Faculty[]>(`/faculty?academic_year=${event.academic_year}`);
		} catch (error) {
			listProblem = messageOf(error);
		}
	});

	async function save(allocate: boolean) {
		needsInCharge = allocate && inCharge === null;
		if (needsInCharge) {
			await tick();
			document.getElementById('team-problem')?.focus();
			return;
		}
		const team = {
			in_charge_id: allocate ? inCharge : null,
			member_ids: allocate ? members.filter((id) => id !== inCharge) : []
		};
		const path = `/events/${event.id}`;
		const worked = await sending.run(() =>
			review
				? api(`${path}/approve`, { method: 'POST', body: { version, ...team } })
				: api(`${path}/team`, { method: 'PUT', body: { version, ...team } })
		);
		if (worked) onsaved(review ? 'Event approved.' : 'Team saved.');
	}
</script>

{#snippet table(people: Faculty[], caption: string)}
	<table>
		<caption class="visually-hidden">{caption}</caption>
		<thead>
			<tr>
				<th scope="col">Faculty</th>
				{#if choosesInCharge}<th scope="col">In-charge</th>{/if}
				<th scope="col">Member</th>
			</tr>
		</thead>
		<tbody>
			{#each people as person (person.id)}
				<tr>
					<th scope="row">
						{person.name}{#if person.is_hod}, HOD{/if}
						<span class="hint">
							{person.department.name}, {person.event_count}
							{person.event_count === 1 ? 'event' : 'events'} in {academicYearName(event.academic_year)}
							{#if person.id === event.created_by.id}<br />Added this event{/if}
						</span>
					</th>
					{#if choosesInCharge}
						<td>
							<label>
								<input
									type="radio"
									name="in-charge"
									value={person.id}
									bind:group={inCharge}
									onchange={() => (needsInCharge = false)}
									aria-label="{person.name} as in-charge"
								/>
							</label>
						</td>
					{/if}
					<td>
						<label>
							{#if person.id === inCharge}
								<span class="hint" aria-hidden="true">–</span>
							{:else}
								<input
									type="checkbox"
									value={person.id}
									bind:group={members}
									aria-label="{person.name} as member"
								/>
							{/if}
						</label>
					</td>
				</tr>
			{/each}
		</tbody>
	</table>
{/snippet}

<form
	class="form"
	onsubmit={(submit) => {
		submit.preventDefault();
		save(true);
	}}
>
	<p>
		<strong>{event.title}</strong><br />
		{dateRange(event.start_date, event.end_date)}. Added by {event.created_by.name}.
	</p>
	{#if sending.problem}
		<div role="alert">
			<p class="problem">{sending.problem}</p>
			{#if sending.conflict}
				<Button icon={X} motion="turn" onclick={onconflict}>Go back to the latest event</Button>
			{/if}
		</div>
	{/if}
	{#if listProblem}<p class="problem" role="alert">{listProblem}</p>{/if}
	{#if !choosesInCharge && event.team.in_charge}
		<p>In-charge: {event.team.in_charge.name}</p>
	{/if}
	<p class="problem" id="team-problem" tabindex="-1" hidden={!needsInCharge}>
		Choose the in-charge first.
	</p>

	{#if faculty.length}
		{@render table(near, 'Faculty from the event’s departments')}
		{#if others.length}
			<details open={others.some(chosen)}>
				<summary>Faculty from other departments</summary>
				{@render table(others, 'Faculty from other departments')}
			</details>
		{/if}
	{/if}

	<div class="form-actions">
		{#if review}
			<Button icon={Undo2} motion="back" variant="alert" onclick={onreturn}>Send back</Button>
			<Button icon={Check} motion="grow" onclick={() => save(false)}>Approve, allocate later</Button>
		{:else}
			<Button icon={X} motion="turn" variant="quiet" onclick={oncancel}>Cancel</Button>
		{/if}
		<Button
			type="submit"
			variant="main"
			icon={choosesInCharge ? UserCheck : Users}
			motion="grow"
			progress={sending.working ? 'working' : 'idle'}
			workingText="Saving"
		>
			{review ? 'Approve and allocate' : 'Save team'}
		</Button>
	</div>
</form>

<style>
	table {
		inline-size: 100%;
		border-collapse: collapse;
	}

	thead th {
		padding-block: 0.25rem;
		font-size: 0.9375rem;

		&:not(:first-child) {
			text-align: center;
		}
	}

	th {
		text-align: start;
	}

	tbody tr {
		border-block-start: 1px solid var(--line);
	}

	tbody th {
		padding-block: 0.5rem;
		font-weight: 600;

		.hint {
			display: block;
			font-weight: 400;
		}
	}

	td {
		inline-size: 5rem;
		text-align: center;
	}

	td label {
		display: inline-grid;
		place-items: center;
		inline-size: 44px;
		block-size: 44px;
	}

	input {
		inline-size: 1.25rem;
		block-size: 1.25rem;
	}

	summary {
		padding-block: 0.75rem;
		color: var(--link);
		font-weight: 700;
		cursor: pointer;
	}

	.problem {
		outline: none;
	}
</style>
