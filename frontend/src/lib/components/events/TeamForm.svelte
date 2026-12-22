<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import Undo2 from '@lucide/svelte/icons/undo-2';
	import UserCheck from '@lucide/svelte/icons/user-check';
	import Users from '@lucide/svelte/icons/users';
	import X from '@lucide/svelte/icons/x';
	import { untrack } from 'svelte';
	import { api, messageOf, type EventDetails, type Faculty } from '#lib/api.ts';
	import { academicYearName, dateRange } from '#lib/dates.ts';
	import { Submission, focusFirstProblem } from '#lib/submission.svelte.ts';
	import Button from '../Button.svelte';
	import Field from '../Field.svelte';
	import MultiSelect from '../MultiSelect.svelte';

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
	let form: HTMLFormElement;
	const choosesInCharge = $derived(review || event.can.includes('set_in_charge'));
	const hosts = $derived(new Set(event.departments.map((d) => d.id)));
	/** By department, with the departments of the event first. */
	const groups = $derived.by(() => {
		const hostFirst = faculty.toSorted(
			(a, b) => Number(hosts.has(b.department.id)) - Number(hosts.has(a.department.id))
		);
		return [...Map.groupBy(hostFirst, (person) => person.department.name)];
	});
	const events = (person: Faculty) =>
		`${person.event_count} ${person.event_count === 1 ? 'event' : 'events'}`;
	const label = (person: Faculty) => (person.is_hod ? `${person.name}, HOD` : person.name);
	const options = $derived(
		groups.flatMap(([group, people]) =>
			people
				.filter((person) => person.id !== inCharge)
				.map((person) => ({ id: person.id, name: label(person), hint: events(person), group }))
		)
	);

	async function load() {
		try {
			faculty = await api<Faculty[]>(`/faculty?academic_year=${event.academic_year}`);
		} catch (error) {
			listProblem = messageOf(error);
		}
	}
	const loaded = load();


	async function save(allocate: boolean) {
		await loaded; // The list of people may still be on its way.
		needsInCharge = allocate && inCharge === null;
		if (needsInCharge) return focusFirstProblem(form);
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

<form
	class="form"
	bind:this={form}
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
	{#if choosesInCharge && faculty.length}
		<Field
			label="In-charge"
			error={needsInCharge ? 'Choose the in-charge first.' : sending.fields.in_charge_id}
		>
			{#snippet control(props)}
				<select
					{...props}
					class="input"
					bind:value={inCharge}
					onchange={() => {
						needsInCharge = false;
						members = members.filter((id) => id !== inCharge);
					}}
				>
					<option value={null} disabled>Choose a person</option>
					{#each groups as [group, people] (group)}
						<optgroup label={group}>
							{#each people as person (person.id)}
								<option value={person.id}>{label(person)} ({events(person)})</option>
							{/each}
						</optgroup>
					{/each}
				</select>
			{/snippet}
		</Field>
	{:else if !choosesInCharge && event.team.in_charge}
		<p>In-charge: <strong>{event.team.in_charge.name}</strong></p>
	{/if}
	<MultiSelect
		label="Team members"
		optional
		placeholder="Type a name or department"
		hint="The numbers show each person’s events in {academicYearName(event.academic_year)}."
		{options}
		error={sending.fields.member_ids}
		bind:chosen={members}
	/>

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
