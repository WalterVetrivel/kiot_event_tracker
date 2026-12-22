<script lang="ts">
	import CalendarCheck from '@lucide/svelte/icons/calendar-check';
	import ChevronLeft from '@lucide/svelte/icons/chevron-left';
	import ChevronRight from '@lucide/svelte/icons/chevron-right';
	import Plus from '@lucide/svelte/icons/plus';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { adding } from '#lib/adding.svelte.ts';
	import Button from '#lib/components/Button.svelte';
	import EventRow from '#lib/components/events/EventRow.svelte';
	import { WEEKDAYS, monthWeeks, touchesMonth } from '#lib/calendar.ts';
	import { academicYearName, dateRange, today } from '#lib/dates.ts';
	import { withQuery } from '#lib/links.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const KINDS = {
		upcoming: 'Upcoming',
		complete: 'Past, files complete',
		missing: 'Files missing',
		waiting: 'Waiting for approval'
	};

	const month = $derived(Temporal.PlainYearMonth.from(data.month));
	const name = $derived(
		month.toPlainDate({ day: 1 }).toLocaleString('en-GB', { month: 'long', year: 'numeric' })
	);
	const weeks = $derived(monthWeeks(month, data.events));
	const inMonth = $derived(data.events.filter((event) => touchesMonth(event, month)));
	const now = today().toString();

	const strip = $derived(
		Array.from({ length: 12 }, (_, i) => {
			const each = Temporal.PlainYearMonth.from({ year: data.year, month: 7 }).add({ months: i });
			const first = each.toPlainDate({ day: 1 });
			return {
				key: each.toString(),
				short: first.toLocaleString('en-GB', { month: 'short' }),
				year: each.year,
				events: data.events.filter((event) => touchesMonth(event, each))
			};
		})
	);

	const show = (key: string) => goto(withQuery(page.url, { month: key, day: null }), { reset: false });
	const longDay = (day: string) =>
		Temporal.PlainDate.from(day).toLocaleString('en-GB', { dateStyle: 'full' });
	const eventsOn = (day: string) =>
		data.events.filter((event) => event.start_date <= day && event.end_date >= day).length;

	let chosen = $state<HTMLElement>();
	async function choose(day: string) {
		await goto(withQuery(page.url, { month: day.slice(0, 7), day }), { replace: true, reset: false });
		const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
		chosen?.scrollIntoView({ block: 'nearest', behavior: calm ? 'instant' : 'smooth' });
	}

	const step = (months: number) => show(month.add({ months }).toString());
	const count = (number: number) => `${number} ${number === 1 ? 'event' : 'events'}`;
</script>

<svelte:head>
	<title>{name} | KIOT Event Tracker</title>
</svelte:head>

<div class="top">
	<h1>Calendar, {academicYearName(data.year)}</h1>
	<div class="scope" role="group" aria-label="Whose events">
		<a
			href={withQuery(page.url, { scope: null })}
			aria-current={data.all ? undefined : 'true'}
			data-sveltekit-reset="false"
		>
			{data.me.is_hod ? data.me.department.code : 'My events'}
		</a>
		<a
			href={withQuery(page.url, { scope: 'all' })}
			aria-current={data.all ? 'true' : undefined}
			data-sveltekit-reset="false"
		>
			All departments
		</a>
	</div>
</div>

<nav class="year" aria-label="Months in {academicYearName(data.year)}">
	{#each strip as item (item.key)}
		<a
			href={withQuery(page.url, { month: item.key, day: null })}
			aria-current={item.key === data.month ? 'date' : undefined}
			data-sveltekit-reset="false"
		>
			<span class="dots" aria-hidden="true">
				{#each item.events.slice(0, 5) as event (event.id)}<i data-kind={event.kind}></i>{/each}
			</span>
			<span>{item.short}<span class="visually-hidden">&nbsp;{item.year}, {count(item.events.length)}</span></span>
		</a>
	{/each}
</nav>

<div class="bar">
	<h2 aria-live="polite">{name}</h2>
	<div>
		<Button icon={ChevronLeft} motion="back" label="Previous month" onclick={() => step(-1)} />
		<Button icon={CalendarCheck} motion="grow" onclick={() => show(now.slice(0, 7))}>Today</Button>
		<Button icon={ChevronRight} motion="forward" label="Next month" onclick={() => step(1)} />
	</div>
</div>

<section class="month" aria-label={name}>
	<div class="weekdays" aria-hidden="true">
		{#each WEEKDAYS as day (day)}<span>{day}</span>{/each}
	</div>
	{#each weeks as week (week.days[0].date)}
		<div class="week" style:--lanes={week.lanes}>
			{#each week.days as day, i (day.date)}
				<button
					type="button"
					class={['day', { outside: !day.inMonth, today: day.date === now }]}
					style:grid-column={i + 1}
					aria-pressed={day.date === data.day}
					aria-label="{longDay(day.date)}, {count(eventsOn(day.date))}"
					onclick={() => choose(day.date)}
				>
					<time datetime={day.date}>{day.number}</time>
				</button>
			{/each}
			{#each week.bars as bar (bar.event.id)}
				<a
					href={withQuery(page.url, { event: bar.event.id })}
					class={['event', { continued: bar.continued, continues: bar.continues }]}
					data-kind={bar.event.kind}
					style:grid-column="{bar.column} / span {bar.days}"
					style:grid-row={bar.lane + 2}
					tabindex={bar.repeated ? -1 : undefined}
					aria-hidden={bar.repeated ? 'true' : undefined}
					aria-label="{bar.event.title}, {dateRange(bar.event.start_date, bar.event.end_date)}, {KINDS[
						bar.event.kind
					]}"
					title={bar.event.title}
					data-sveltekit-reset="false"
				>
					{bar.event.title}
				</a>
			{/each}
		</div>
	{/each}
</section>

<ul class="key" aria-label="Colours">
	{#each Object.entries(KINDS) as [kind, label] (kind)}
		<li><i data-kind={kind}></i> {label}</li>
	{/each}
</ul>

{#if data.day}
	<section class="chosen" aria-labelledby="day-heading" bind:this={chosen}>
		<div class="bar">
			<h2 id="day-heading" aria-live="polite">{longDay(data.day)}</h2>
			<Button icon={Plus} motion="turn" onclick={() => adding.show(data.day!)}>
				Add event on this day
			</Button>
		</div>
		{#if data.dayEvents.length}
			<ul>
				{#each data.dayEvents as event (event.id)}<EventRow {event} />{/each}
			</ul>
		{:else}
			<p>There are no events on this day.</p>
		{/if}
	</section>
{:else}
	<p class="hint choose">Choose a day to see its events, or to add one.</p>

	<section class="agenda" aria-labelledby="agenda-heading">
		<h2 id="agenda-heading">Events in {name}</h2>
		{#if inMonth.length}
			<ul>
				{#each inMonth as event (event.id)}
					<li>
						<a href={withQuery(page.url, { event: event.id })} data-sveltekit-reset="false">
							{event.title}
						</a>
						<p>{dateRange(event.start_date, event.end_date)}</p>
						<p class="hint"><i data-kind={event.kind}></i> {KINDS[event.kind]}</p>
					</li>
				{/each}
			</ul>
		{:else}
			<p>There are no events this month.</p>
		{/if}
	</section>
{/if}

<style>
	.top,
	.bar {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem 1rem;
	}

	.scope {
		display: flex;
		border: 1px solid var(--link);
		border-radius: 10px;

		a {
			display: grid;
			place-items: center;
			min-block-size: 44px;
			padding-inline: 1rem;
			border-radius: 9px;
			font-weight: 700;
			text-decoration: none;

			&[aria-current] {
				background: var(--link);
				color: var(--page);
			}
		}
	}

	i {
		display: inline-block;
		inline-size: 0.75rem;
		block-size: 0.75rem;
		border: var(--edge, 0);
		border-radius: 3px;
		background: var(--fill);
	}

	.year {
		display: grid;
		grid-template-columns: repeat(12, 1fr);
		gap: 0.25rem;
		margin-block: 1.25rem;

		@media (width < 800px) {
			grid-template-columns: repeat(6, 1fr);
		}

		a {
			display: grid;
			justify-items: center;
			align-content: end;
			gap: 0.25rem;
			min-block-size: 48px;
			padding: 0.35rem 0.1rem;
			border-radius: 8px;
			color: var(--text);
			font-weight: 600;
			text-decoration: none;

			&[aria-current] {
				background: var(--link);
				color: var(--page);
			}
		}
	}

	.dots {
		display: flex;
		gap: 2px;
		min-block-size: 0.5rem;

		i {
			inline-size: 0.5rem;
			block-size: 0.5rem;
			border-width: 1px;
			border-style: solid;
			border-radius: 2px;
			outline: 1px solid var(--page);
		}
	}

	@media (hover: hover) {
		.day:hover,
		.year a:not([aria-current]):hover,
		.scope a:not([aria-current]):hover {
			background: var(--link-tint);
		}
	}

	.bar {
		margin-block-end: 0.75rem;

		& > div {
			display: flex;
			gap: 0.5rem;
		}
	}

	.month {
		border: 1px solid var(--line);
		border-radius: 10px;
		overflow: clip;
	}

	.weekdays,
	.week {
		display: grid;
		grid-template-columns: repeat(7, minmax(0, 1fr));
	}

	.weekdays {
		color: var(--text-quiet);
		font-size: 0.875rem;
		font-weight: 700;
		text-align: center;

		span {
			padding-block: 0.35rem;
		}
	}

	.week {
		grid-template-rows: 2.25rem repeat(var(--lanes), auto) minmax(0.5rem, 1fr);
		row-gap: 3px;
		min-block-size: 6.5rem;
		border-block-start: 1px solid var(--line);
	}

	.day {
		grid-row: 1 / -1;
		display: flex;
		align-items: start;
		padding: 0.35rem;
		border: 0;
		border-inline-start: 1px solid var(--line);
		background: none;
		color: inherit;
		cursor: pointer;

		&:focus-visible {
			outline-offset: -3px;
		}

		&[aria-pressed='true'] {
			box-shadow: inset 0 0 0 2px var(--link);
		}

		&:first-child {
			border-inline-start: 0;
		}

		&.outside {
			background: var(--link-tint);

			time {
				color: var(--text-quiet);
			}
		}

		&.today time {
			background: var(--link);
			color: var(--page);
			font-weight: 700;
		}
	}

	time {
		display: grid;
		place-items: center;
		inline-size: 1.75rem;
		block-size: 1.75rem;
		border-radius: 50%;
		font-size: 0.9375rem;
	}

	.event {
		z-index: 1;
		min-inline-size: 0;
		margin-inline: 3px;
		padding: 0.2rem 0.45rem;
		border: var(--edge, 2px solid transparent);
		border-radius: 6px;
		background: var(--fill);
		color: var(--on-fill);
		font-size: 0.875rem;
		font-weight: 700;
		line-height: 1.3;
		overflow: hidden;
		text-decoration: none;
		text-overflow: ellipsis;
		white-space: nowrap;

		&.continued {
			margin-inline-start: 0;
			border-inline-start-width: 0;
			border-start-start-radius: 0;
			border-end-start-radius: 0;
		}

		&.continues {
			margin-inline-end: 0;
			border-inline-end-width: 0;
			border-start-end-radius: 0;
			border-end-end-radius: 0;
		}

		&:hover {
			text-decoration: underline;
		}

		&:focus-visible {
			outline-offset: 1px;
			z-index: 2;
		}
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.key {
		display: flex;
		flex-wrap: wrap;
		gap: 0.35rem 1.25rem;
		margin-block-start: 0.75rem;
		font-size: 0.9375rem;
	}

	.chosen {
		margin-block-start: 1.75rem;
		scroll-margin-block-end: 1rem;
	}

	.choose {
		margin-block-start: 1rem;
	}

	.agenda {
		display: none;
		margin-block-start: 1.5rem;

		h2 {
			margin-block-end: 0.5rem;
			font-size: 1.25rem;
		}

		li {
			padding-block: 0.75rem;
			border-block-start: 1px solid var(--line);
		}

		a {
			font-weight: 700;
		}

		@media (width < 640px) {
			display: block;
		}
	}

	@media (width < 640px) {
		.week {
			min-block-size: 4.5rem;
		}

		.day {
			padding: 0.15rem;
		}

		.event {
			padding: 0.15rem 0.2rem;
			font-size: 0.75rem;
			text-overflow: clip;
		}
	}
</style>
