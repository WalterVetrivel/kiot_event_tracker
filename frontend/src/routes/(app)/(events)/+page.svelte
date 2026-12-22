<script lang="ts">
	import Plus from '@lucide/svelte/icons/plus';
	import RotateCcw from '@lucide/svelte/icons/rotate-ccw';
	import Send from '@lucide/svelte/icons/send';
	import UserCheck from '@lucide/svelte/icons/user-check';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { adding } from '#lib/adding.svelte.ts';
	import Button from '#lib/components/Button.svelte';
	import Modal from '#lib/components/Modal.svelte';
	import ActionList from '#lib/components/events/ActionList.svelte';
	import PersonLink from '#lib/components/PersonLink.svelte';
	import DeletedEvents from '#lib/components/events/DeletedEvents.svelte';
	import EventRow from '#lib/components/events/EventRow.svelte';
	import EventSection from '#lib/components/events/EventSection.svelte';
	import Toolbar from '#lib/components/events/Toolbar.svelte';
	import { countActive } from '#lib/filters.ts';
	import { withQuery } from '#lib/links.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let seeingDeleted = $state(false);

	const openAt = (id: number, step: App.PageState['step']) =>
		goto(withQuery(page.url, { event: id }), { reset: false, state: { step } });

	const filtered = $derived(countActive(page.url) > 0 || data.filters.q !== '');
	const waiting = $derived((data.queue?.to_approve.length ?? 0) + (data.queue?.to_allocate.length ?? 0));
	const emptyUpcoming = $derived(
		filtered
			? 'No upcoming events match these filters.'
			: data.me.is_hod || data.filters.all
				? 'There are no upcoming events. Add one to get started.'
				: 'You have no upcoming events. They appear here once an HOD puts you on a team.'
	);
	const emptyPast = $derived(
		filtered ? 'No past events match these filters.' : 'There are no past events this academic year.'
	);
</script>

<svelte:head>
	<title>{data.event ? `${data.event.title} | ` : ''}KIOT Event Tracker</title>
</svelte:head>

<div class="top">
	<div>
		<h1>{data.filters.q ? 'Search results' : data.me.is_hod ? `${data.me.department.code} events` : 'Your events'}</h1>
		<p>
			{#if data.incomplete}
				<a href={withQuery(page.url, { scope: null, missing: 'any', year: 'all' })} data-sveltekit-reset="false">
					{data.incomplete} past {data.incomplete === 1 ? 'event is' : 'events are'} missing files</a
				>
			{:else}
				No past events are missing files.
			{/if}
		</p>
	</div>
	<Button icon={Plus} motion="turn" variant="main" onclick={() => adding.show()}>Add event</Button>
</div>

{#if data.filters.q}
	<!-- Only the results matter while searching. -->
{:else if data.queue && waiting}
	<ActionList title="Needs your action" count={waiting}>
			{#each data.queue.to_approve as event (event.id)}
				<EventRow {event}>
					{#snippet note()}
						<p>Added by <PersonLink person={event.created_by} /></p>
					{/snippet}
					{#snippet action()}
						<Button icon={UserCheck} motion="grow" onclick={() => openAt(event.id, 'review')}>
							Review<span class="visually-hidden">&nbsp;{event.title}</span>
						</Button>
					{/snippet}
				</EventRow>
			{/each}
			{#each data.queue.to_allocate as event (event.id)}
				<EventRow {event}>
					{#snippet action()}
						<Button icon={UserCheck} motion="grow" onclick={() => openAt(event.id, 'team')}>
							Set in-charge<span class="visually-hidden">&nbsp;for {event.title}</span>
						</Button>
					{/snippet}
				</EventRow>
			{/each}
	</ActionList>
{:else if data.sent.length}
	<ActionList title="Sent to your HOD" count={data.sent.length}>
			{#each data.sent as event (event.id)}
				<EventRow {event}>
					{#snippet note()}
						{#if event.state === 'returned'}
							<p><strong>The HOD’s reason:</strong> {event.return_reason}</p>
						{/if}
					{/snippet}
					{#snippet action()}
						{#if event.can.includes('resubmit')}
							<Button icon={Send} motion="forward" onclick={() => openAt(event.id, 'edit')}>
								Edit and send again<span class="visually-hidden">&nbsp;{event.title}</span>
							</Button>
						{/if}
					{/snippet}
				</EventRow>
			{/each}
	</ActionList>
{/if}

<Toolbar
	filters={data.filters}
	lists={data.lists}
	me={data.me}
	total={data.upcoming.list.total + data.past.list.total}
/>
<EventSection title="Upcoming" {...data.upcoming} empty={emptyUpcoming} />
<EventSection title="Past" {...data.past} empty={emptyPast} />

{#if data.me.is_hod}
	<div class="deleted">
		<Button icon={RotateCcw} motion="tilt" variant="quiet" onclick={() => (seeingDeleted = true)}>
			Deleted events
		</Button>
	</div>
	<Modal bind:open={seeingDeleted} title="Deleted events">
		{#if seeingDeleted}<DeletedEvents onchoose={() => (seeingDeleted = false)} />{/if}
	</Modal>
{/if}

<style>
	.top {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
	}

	h1 + p {
		margin-block-start: 0.35rem;
	}

	.deleted {
		margin-block-start: 2rem;
	}
</style>
