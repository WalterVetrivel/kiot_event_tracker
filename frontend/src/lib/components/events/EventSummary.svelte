<script lang="ts">
	import Building2 from '@lucide/svelte/icons/building-2';
	import CalendarDays from '@lucide/svelte/icons/calendar-days';
	import IdCard from '@lucide/svelte/icons/id-card';
	import Layers from '@lucide/svelte/icons/layers';
	import MapPin from '@lucide/svelte/icons/map-pin';
	import Pencil from '@lucide/svelte/icons/pencil';
	import RotateCcw from '@lucide/svelte/icons/rotate-ccw';
	import Send from '@lucide/svelte/icons/send';
	import Tag from '@lucide/svelte/icons/tag';
	import UserCheck from '@lucide/svelte/icons/user-check';
	import UserRound from '@lucide/svelte/icons/user-round';
	import UserX from '@lucide/svelte/icons/user-x';
	import Users from '@lucide/svelte/icons/users';
	import UsersRound from '@lucide/svelte/icons/users-round';
	import type { DocumentInfo, EventDetails, FileType, Me } from '#lib/api.ts';
	import { dateRange, moment } from '#lib/dates.ts';
	import Bin from '#lib/icons/Bin.svelte';
	import { PERSON_TYPES, activity, whoApproves } from '#lib/wording.ts';
	import Button from '../Button.svelte';
	import PersonLink from '../PersonLink.svelte';
	import FileList from './FileList.svelte';
	import Status from './Status.svelte';

	export type Step = 'edit' | 'team' | 'review' | 'delete' | 'people';

	interface Props {
		event: EventDetails;
		me: Me;
		restoring: boolean;
		onstep: (step: Step) => void;
		onrestore: () => void;
		onadd: (type: FileType) => void;
		onremove: (document: DocumentInfo) => void;
		ontext: (document: DocumentInfo) => void;
	}

	let { event, me, restoring, onstep, onrestore, onadd, onremove, ontext }: Props = $props();

	const can = (action: string) => event.can.includes(action);
	const team = $derived([
		...(event.team.in_charge ? [{ ...event.team.in_charge, role: 'In-charge' }] : []),
		...event.team.members.map((member) => ({ ...member, role: 'Member' }))
	]);
	const names = (items: { name: string }[]) => items.map((item) => item.name).join(', ');
</script>

<p class="when">
	<strong><CalendarDays /> {dateRange(event.start_date, event.end_date)}</strong>
	<Status {event} deleted={can('restore')} />
</p>

{#if event.state === 'pending'}
	<p class="note">{whoApproves(event)}</p>
{:else if event.state === 'returned'}
	<p class="note"><strong>Sent back by the HOD:</strong> {event.return_reason}</p>
{/if}

{#if event.can.some((action) => action !== 'files')}
	<div class="actions">
		{#if can('approve')}
			<Button icon={UserCheck} motion="grow" variant="main" onclick={() => onstep('review')}>
				Review
			</Button>
		{/if}
		{#if can('set_in_charge')}
			<Button
				icon={UserCheck}
				motion="grow"
				variant={event.team.in_charge ? 'standard' : 'main'}
				onclick={() => onstep('team')}
			>
				{event.team.in_charge ? 'Change team' : 'Set in-charge'}
			</Button>
		{:else if can('set_members')}
			<Button icon={Users} motion="grow" onclick={() => onstep('team')}>Choose members</Button>
		{/if}
		{#if can('resubmit')}
			<Button icon={Send} motion="forward" variant="main" onclick={() => onstep('edit')}>
				Edit and send again
			</Button>
		{:else if can('edit')}
			<Button icon={Pencil} motion="tilt" onclick={() => onstep('edit')}>Edit</Button>
		{/if}
		{#if can('delete')}
			<Button icon={Bin} motion="lid" variant="alert" onclick={() => onstep('delete')}>
				{event.created_by.id === me.id && event.state !== 'approved' ? 'Withdraw' : 'Delete'}
			</Button>
		{/if}
		{#if can('restore')}
			<Button
				icon={RotateCcw}
				motion="tilt"
				variant="main"
				progress={restoring ? 'working' : 'idle'}
				workingText="Restoring"
				onclick={onrestore}
			>
				Restore event
			</Button>
		{/if}
	</div>
{/if}

<div class={{ columns: event.state === 'approved' }}>
	{#if event.state === 'approved'}
		<section aria-labelledby="files-heading">
			<h2 id="files-heading">Files</h2>
			<FileList {event} {onadd} {onremove} {ontext} />
		</section>
	{/if}
	<div class="side">
		{#if event.state === 'approved'}
			<section aria-labelledby="team-heading">
				<h2 id="team-heading">Team</h2>
				{#if !event.team.in_charge}<p class="problem fact"><UserX /> No in-charge yet</p>{/if}
				<ul>
					{#each team as person (person.id)}
						<li class="fact">
							{#if person.role === 'In-charge'}<UserCheck />{:else}<UserRound />{/if}
							<span><PersonLink {person} /> <span class="hint">{person.role}</span></span>
						</li>
					{/each}
				</ul>
			</section>
			{#if can('files') || event.resource_persons.length}
				<section aria-labelledby="people-heading">
					<h2 id="people-heading">Resource persons</h2>
					{#each event.resource_persons as person (person.id)}
						<div class="person">
							<p>{person.name} <span class="hint">{PERSON_TYPES[person.type]}</span></p>
							<p class="hint">
								{[person.designation, person.organisation].filter(Boolean).join(', ')}
							</p>
							{#if !person.confirmed}<p class="problem">Not confirmed yet</p>{/if}
						</div>
					{:else}
						<p class="hint">None recorded</p>
					{/each}
					{#if can('files')}
						<Button icon={IdCard} motion="tilt" onclick={() => onstep('people')}>
							{event.resource_persons.some((person) => !person.confirmed)
								? 'Check and confirm'
								: event.resource_persons.length
									? 'Change details'
									: 'Add details'}
						</Button>
					{/if}
				</section>
			{/if}
		{/if}
		<section aria-labelledby="details-heading">
			<h2 id="details-heading">Details</h2>
			<dl>
				<dt><Building2 /> Host</dt>
				<dd>{event.host_department.name}</dd>
				<dt><Layers /> Departments</dt>
				<dd>{names(event.departments)}</dd>
				<dt><UsersRound /> Clubs</dt>
				<dd>{names(event.clubs) || 'None'}</dd>
				<dt><Tag /> Category</dt>
				<dd>{event.category?.name ?? 'Not set'}</dd>
				<dt><MapPin /> Venue</dt>
				<dd>{event.venue ?? 'Not set'}</dd>
			</dl>
		</section>
		<details>
			<summary>Activity ({event.activity.length})</summary>
			<ol>
				{#each event.activity as entry (entry.id)}
					{const { what, details } = $derived(activity(entry))}
					<li>
						<p>{what}</p>
						{#each details as detail, i (i)}<p class="hint">{detail}</p>{/each}
						<p class="hint">
							{entry.by.name}, {moment(entry.at)}{#if entry.via_assistant}, with the assistant{/if}
						</p>
					</li>
				{/each}
			</ol>
		</details>
	</div>
</div>

<style>
	.when {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.4rem 0.75rem;

		strong {
			display: flex;
			align-items: center;
			gap: 0.4rem;
		}
	}

	:is(.when strong, .fact, dt) :global(svg) {
		flex: none;
		inline-size: 1.1rem;
		block-size: 1.1rem;
		color: var(--link);
	}

	.fact {
		display: flex;
		align-items: center;
		gap: 0.5rem;

		&.problem :global(svg) {
			color: inherit;
		}
	}

	.note {
		margin-block-start: 0.75rem;
		padding: 0.75rem 1rem;
		border-radius: 10px;
		background: var(--link-tint);
	}

	.actions {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
		margin-block-start: 1rem;
	}

	.columns {
		display: grid;
		gap: 0 2.5rem;

		@media (width >= 800px) {
			grid-template-columns: 1.35fr 1fr;
		}
	}

	section,
	details {
		margin-block-start: 1.5rem;
	}

	h2 {
		margin-block-end: 0.5rem;
		font-size: 1.125rem;
	}

	.side ul,
	ol {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.side ul li,
	.person {
		padding-block: 0.25rem;
	}

	.person:last-of-type {
		margin-block-end: 0.5rem;
	}

	dl {
		display: grid;
		grid-template-columns: auto 1fr;
		gap: 0.35rem 1.25rem;
		margin: 0;
	}

	dt {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		block-size: 1.5em;
		color: var(--text-quiet);
	}

	dd {
		margin: 0;
		overflow-wrap: anywhere;
	}

	summary {
		min-block-size: 44px;
		color: var(--link);
		font-weight: 700;
		line-height: 44px;
		cursor: pointer;
	}

	ol li {
		padding-block: 0.6rem;
		border-block-start: 1px solid var(--line);
		overflow-wrap: anywhere;
	}
</style>
