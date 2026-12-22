<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { api, messageOf, type EventInfo, type EventList } from '#lib/api.ts';
	import { dateRange } from '#lib/dates.ts';
	import { withQuery } from '#lib/links.ts';

	let { onchoose }: { onchoose: () => void } = $props();

	let events = $state<EventInfo[]>();
	let problem = $state('');

	onMount(async () => {
		try {
			events = (await api<EventList>('/events?deleted=true&page_size=100')).items;
		} catch (error) {
			problem = messageOf(error);
		}
	});
</script>

<p>Events can be restored for 30 days after they are deleted.</p>
{#if problem}<p class="problem" role="alert">{problem}</p>{/if}
{#if events?.length === 0}<p>There are no deleted events.</p>{/if}
<ul>
	{#each events as event (event.id)}
		<li>
			<a
				href={withQuery(page.url, { event: event.id })}
				data-sveltekit-reset="false"
				onclick={onchoose}>{event.title}</a
			>
			<p class="hint">{dateRange(event.start_date, event.end_date)}</p>
		</li>
	{/each}
</ul>

<style>
	ul {
		margin: 1rem 0 0;
		padding: 0;
		list-style: none;
	}

	p + p {
		margin-block-start: 1rem;
	}

	li {
		padding-block: 0.75rem;
		border-block-start: 1px solid var(--line);
	}

	a {
		font-weight: 700;
	}
</style>
