<script lang="ts">
	import ChevronDown from '@lucide/svelte/icons/chevron-down';
	import { api, messageOf, type EventInfo, type EventList } from '#lib/api.ts';
	import { toasts } from '#lib/toasts.svelte.ts';
	import Button from '../Button.svelte';
	import EventRow from './EventRow.svelte';

	interface Props {
		title: string;
		list: EventList;
		/** The request that gave the list, for asking for its next page. */
		path: string;
		empty: string;
	}

	let { title, list, path, empty }: Props = $props();

	const id = $props.id();
	// Later pages belong to one list. A new list starts again from its first page.
	let later = $derived.by<{ items: EventInfo[]; page: number }>(() => ({
		items: [],
		page: list.page
	}));
	const events = $derived([...list.items, ...later.items]);
	let loading = $state(false);

	async function showMore() {
		loading = true;
		const asked = list;
		try {
			const next = await api<EventList>(`${path}&page=${later.page + 1}`);
			if (asked === list) later = { items: [...later.items, ...next.items], page: next.page };
		} catch (error) {
			toasts.show(messageOf(error), 'problem');
		} finally {
			loading = false;
		}
	}
</script>

<section aria-labelledby={id}>
	<h2 {id}>{title} <span>{list.total}</span></h2>
	{#if events.length}
		<ul>
			{#each events as event (event.id)}<EventRow {event} />{/each}
		</ul>
	{:else}
		<p>{empty}</p>
	{/if}
	{#if events.length < list.total}
		<Button
			icon={ChevronDown}
			motion="down"
			progress={loading ? 'working' : 'idle'}
			workingText="Loading"
			onclick={showMore}
		>
			Show more
		</Button>
	{/if}
</section>

<style>
	section {
		margin-block-start: 2rem;
	}

	h2 {
		margin-block-end: 0.75rem;
		font-size: 1.375rem;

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
</style>
