<script lang="ts">
	import CircleCheck from '@lucide/svelte/icons/circle-check';
	import Clock from '@lucide/svelte/icons/clock';
	import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
	import type { Snippet } from 'svelte';
	import { page } from '$app/state';
	import type { EventInfo } from '#lib/api.ts';
	import { dateRange, shortMonth } from '#lib/dates.ts';
	import { withQuery } from '#lib/links.ts';
	import { FILE_TYPES, list, lowerFirst, missingFiles } from '#lib/wording.ts';

	interface Props {
		event: EventInfo;
		/** Extra words, such as why it needs attention. */
		note?: Snippet;
		action?: Snippet;
	}

	let { event, note, action }: Props = $props();

	const missing = $derived(missingFiles(event).map((type) => lowerFirst(FILE_TYPES[type])));
	const groups = $derived(
		[...event.departments, ...event.clubs].map((group) => group.name).join(', ')
	);
</script>

<li>
	<div class="day" aria-hidden="true">
		<strong>{Number(event.start_date.slice(8))}</strong>
		<span>{shortMonth(event.start_date)}</span>
	</div>
	<div class="main">
		<h3>
			<a href={withQuery(page.url, { event: event.id })} data-sveltekit-reset="false">
				{event.title}
			</a>
		</h3>
		<p>{dateRange(event.start_date, event.end_date)}{#if event.venue}, {event.venue}{/if}</p>
		<p class="hint">{groups}</p>
		{#if note}
			{@render note()}
		{:else if event.state !== 'approved'}
			<p class="state"><Clock /> {event.state === 'pending' ? 'Waiting for approval' : 'Sent back'}</p>
		{:else}
			{#if event.team.in_charge}
				<p class="hint">In-charge: {event.team.in_charge.name}</p>
			{:else}
				<p class="hint">No in-charge yet</p>
			{/if}
			{#if missing.length}
				<p class="state problem"><TriangleAlert /> Missing: {list(missing)}</p>
			{:else if event.when === 'past'}
				<p class="state"><CircleCheck /> All files added</p>
			{/if}
		{/if}
	</div>
	{#if action}<div class="action">{@render action()}</div>{/if}
</li>

<style>
	li {
		display: grid;
		grid-template-columns: 3.5rem 1fr auto;
		gap: 0.25rem 1rem;
		align-items: start;
		padding-block: 1rem;
		border-block-start: 1px solid var(--line);
	}

	.day {
		display: grid;
		justify-items: center;
		padding-block: 0.35rem;
		border-radius: 10px;
		background: var(--link-tint);
		color: var(--link);
		line-height: 1.2;

		strong {
			font-size: 1.375rem;
			font-weight: 800;
		}
	}

	.main {
		min-inline-size: 0;
	}

	h3 {
		font-size: 1.125rem;
		overflow-wrap: anywhere;
	}

	h3 a {
		text-decoration: none;

		&:hover {
			text-decoration: underline;
			text-underline-offset: 3px;
		}
	}

	.state {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		font-size: 0.9375rem;
		font-weight: 700;

		& :global(svg) {
			flex: none;
			inline-size: 1.1rem;
			block-size: 1.1rem;
		}
	}

	@media (width < 640px) {
		li {
			grid-template-columns: 3.25rem 1fr;
		}

		.action {
			grid-column: 2;
			margin-block-start: 0.5rem;
		}
	}
</style>
