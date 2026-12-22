<script lang="ts">
	import Plus from '@lucide/svelte/icons/plus';
	import RotateCcw from '@lucide/svelte/icons/rotate-ccw';
	import Send from '@lucide/svelte/icons/send';
	import UserCheck from '@lucide/svelte/icons/user-check';
	import { goto, invalidate } from '$app/navigation';
	import { page } from '$app/state';
	import Button from '#lib/components/Button.svelte';
	import Modal from '#lib/components/Modal.svelte';
	import DeletedEvents from '#lib/components/events/DeletedEvents.svelte';
	import EventForm from '#lib/components/events/EventForm.svelte';
	import EventRow from '#lib/components/events/EventRow.svelte';
	import EventSection from '#lib/components/events/EventSection.svelte';
	import Toolbar from '#lib/components/events/Toolbar.svelte';
	import { countActive } from '#lib/filters.ts';
	import { withQuery } from '#lib/links.ts';
	import { toasts } from '#lib/toasts.svelte.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let adding = $state(false);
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
		<h1>{data.me.is_hod ? `${data.me.department.code} events` : 'Your events'}</h1>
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
	<Button icon={Plus} motion="turn" variant="main" onclick={() => (adding = true)}>Add event</Button>
</div>

{#if data.queue && waiting}
	<section class="attention" aria-labelledby="attention-heading">
		<h2 id="attention-heading">Needs your action <span>{waiting}</span></h2>
		<ul>
			{#each data.queue.to_approve as event (event.id)}
				<EventRow {event}>
					{#snippet note()}
						<p>Added by {event.created_by.name}. <strong>Waiting for your approval.</strong></p>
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
					{#snippet note()}<p>Approved. <strong>No in-charge yet.</strong></p>{/snippet}
					{#snippet action()}
						<Button icon={UserCheck} motion="grow" onclick={() => openAt(event.id, 'team')}>
							Set in-charge<span class="visually-hidden">&nbsp;for {event.title}</span>
						</Button>
					{/snippet}
				</EventRow>
			{/each}
		</ul>
	</section>
{:else if data.sent.length}
	<section class="attention" aria-labelledby="attention-heading">
		<h2 id="attention-heading">Sent to your HOD <span>{data.sent.length}</span></h2>
		<ul>
			{#each data.sent as event (event.id)}
				<EventRow {event}>
					{#snippet note()}
						{#if event.state === 'returned'}
							<p><strong class="problem">Sent back:</strong> {event.return_reason}</p>
						{:else}
							<p>Waiting for approval</p>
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
		</ul>
	</section>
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

<Modal bind:open={adding} title="Add event" closeOnOutsideClick={false}>
	{#if adding}
		<EventForm
			me={data.me}
			lists={data.lists}
			oncancel={() => (adding = false)}
			onsaved={async (message) => {
				adding = false;
				toasts.show(message);
				await invalidate('app:events');
			}}
		/>
	{/if}
</Modal>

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

	.attention {
		margin-block-start: 1.5rem;
		padding: 1rem 1.25rem 0;
		border: 1px solid var(--line);
		border-inline-start: 5px solid var(--action);
		border-radius: 10px;

		h2 {
			margin-block-end: 0.75rem;
			font-size: 1.25rem;

			span {
				color: var(--text-quiet);
				font-size: 1rem;
				font-weight: 600;
			}
		}

		ul {
			margin: 0;
			padding: 0;
			list-style: none;
		}
	}

	.deleted {
		margin-block-start: 2rem;
	}
</style>
