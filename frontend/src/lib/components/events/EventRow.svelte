<script lang="ts">
	import CalendarDays from '@lucide/svelte/icons/calendar-days';
	import MapPin from '@lucide/svelte/icons/map-pin';
	import UserCheck from '@lucide/svelte/icons/user-check';
	import UserX from '@lucide/svelte/icons/user-x';
	import type { Snippet } from 'svelte';
	import { page } from '$app/state';
	import type { EventInfo } from '#lib/api.ts';
	import { dateRange, shortMonth } from '#lib/dates.ts';
	import { withQuery } from '#lib/links.ts';
	import { eventKind } from '#lib/wording.ts';
	import PersonLink from '../PersonLink.svelte';
	import Status from './Status.svelte';

	interface Props {
		event: EventInfo;
		/** Extra words, such as why it needs attention. */
		note?: Snippet;
		action?: Snippet;
	}

	let { event, note, action }: Props = $props();
</script>

<li class="event">
	<div class="day" data-kind={eventKind(event)} aria-hidden="true">
		<strong>{Number(event.start_date.slice(8))}</strong>
		<span>{shortMonth(event.start_date)}</span>
	</div>
	<div class="main">
		<div class="head">
			<h3>
				<!-- The link covers the whole item, so clicking anywhere on it opens the event. -->
				<a href={withQuery(page.url, { event: event.id })} data-sveltekit-reset="false">
					{event.title}
				</a>
			</h3>
			<Status {event} />
		</div>
		<ul class="facts">
			<li><CalendarDays /> {dateRange(event.start_date, event.end_date)}</li>
			{#if event.venue}<li><MapPin /> {event.venue}</li>{/if}
			{#if event.team.in_charge}
				<li class="above">
					<UserCheck />
					<span><span class="visually-hidden">In-charge:</span> <PersonLink person={event.team.in_charge} /></span>
				</li>
			{:else if event.state === 'approved'}
				<li class="problem"><UserX /> No in-charge yet</li>
			{/if}
		</ul>
		{@render note?.()}
	</div>
	{#if action}<div class="action above">{@render action()}</div>{/if}
</li>

<style>
	.event {
		position: relative;
		display: grid;
		grid-template-columns: 3.5rem 1fr auto;
		gap: 0.25rem 1rem;
		align-items: start;
		margin-inline: -0.75rem;
		padding: 1rem 0.75rem;
		border-radius: 10px;

		/* A line between items, which the hover colour does not run into. */
		&:not(:first-child)::before {
			content: '';
			position: absolute;
			inset-block-start: 0;
			inset-inline: 0.75rem;
			border-block-start: 1px solid var(--line);
		}

		&:has(h3 a:focus-visible) {
			outline: 3px solid var(--link);
			outline-offset: -3px;
		}
	}

	.day {
		display: grid;
		justify-items: center;
		padding-block: 0.35rem;
		border: var(--edge, 2px solid transparent);
		border-radius: 10px;
		background: var(--fill);
		color: var(--on-fill);
		font-weight: 700;
		line-height: 1.2;

		strong {
			font-family: var(--heading-font);
			font-size: 1.375rem;
			font-weight: 700;
		}
	}

	.main {
		display: grid;
		gap: 0.35rem;
		min-inline-size: 0;
	}

	h3 {
		font-size: 1.0625rem;
		overflow-wrap: anywhere;
	}

	h3 a {
		outline: none;
		text-decoration: none;

		&::after {
			content: '';
			position: absolute;
			inset: 0;
		}
	}

	.above {
		position: relative;
		z-index: 1;
	}

	.facts {
		display: flex;
		flex-wrap: wrap;
		gap: 0.15rem 1.1rem;
		margin: 0;
		padding: 0;
		list-style: none;

		li {
			display: flex;
			align-items: center;
			gap: 0.4rem;
		}

		& :global(svg) {
			flex: none;
			inline-size: 1.1rem;
			block-size: 1.1rem;
			color: var(--link);
		}

		.problem :global(svg) {
			color: inherit;
		}
	}

	.head {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.35rem 0.6rem;
	}

	@media (hover: hover) {
		.event:hover {
			background: var(--link-tint);
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		.event {
			transition: background-color 150ms ease-out;
		}
	}

	@media (width < 640px) {
		.event {
			grid-template-columns: 3.25rem 1fr;
		}

		.action {
			grid-column: 2;
			margin-block-start: 0.5rem;
		}
	}
</style>
