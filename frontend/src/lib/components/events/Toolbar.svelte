<script lang="ts">
	import FilterX from '@lucide/svelte/icons/filter-x';
	import SlidersHorizontal from '@lucide/svelte/icons/sliders-horizontal';
	import { untrack } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import type { Me } from '#lib/api.ts';
	import { academicYear, academicYearName, today } from '#lib/dates.ts';
	import { FILTERS, countActive, type FilterName, type Filters } from '#lib/filters.ts';
	import { withQuery } from '#lib/links.ts';
	import type { Lists } from '#lib/lists.ts';
	import Button from '../Button.svelte';

	interface Props {
		filters: Filters;
		lists: Lists;
		me: Me;
		total: number;
	}

	let { filters, lists, me, total }: Props = $props();

	const id = $props.id();
	let opened = $state(false);
	const active = $derived(countActive(page.url));
	const thisYear = String(academicYear(today()));

	// A second change can come before the first has loaded, so it builds on the address asked for.
	let wanted: Parameters<typeof withQuery>[0] | undefined;
	async function apply(changes: Record<string, string | null>) {
		const next = new URL(withQuery(wanted ?? page.url, changes), page.url.origin);
		wanted = next;
		try {
			await goto(next, { replace: true, reset: false });
		} finally {
			if (wanted === next) wanted = undefined;
		}
	}

	// Typing waits for a short pause, so each letter is not a search of its own.
	let words = $state(untrack(() => filters.q));
	let pause: ReturnType<typeof setTimeout> | undefined;
	let asked = untrack(() => filters.q);
	$effect(() => {
		if (filters.q !== asked) words = asked = filters.q;
	});
	function search(wait: number) {
		clearTimeout(pause);
		pause = setTimeout(() => {
			asked = words.trim();
			apply({ q: asked || null });
		}, wait);
	}
	$effect(() => () => clearTimeout(pause));

	interface Choice {
		value: string;
		label: string;
	}
	const named = (items: { id: number; name: string }[]): Choice[] =>
		items.map((item) => ({ value: String(item.id), label: item.name }));

	const selects = $derived<{ name: FilterName; label: string; choices: Choice[] }[]>([
		{
			name: 'year',
			label: 'Academic year',
			choices: [
				{ value: 'all', label: 'All years' },
				...lists.years.map((year) => ({ value: String(year), label: academicYearName(year) }))
			]
		},
		{
			name: 'faculty',
			label: 'Faculty',
			choices: [{ value: '', label: 'All faculty' }, ...named(lists.faculty)]
		},
		{
			name: 'department',
			label: 'Department',
			choices: [{ value: '', label: 'All departments' }, ...named(lists.departments)]
		},
		{
			name: 'club',
			label: 'Club',
			choices: [{ value: '', label: 'All clubs' }, ...named(lists.clubs)]
		},
		{
			name: 'category',
			label: 'Category',
			choices: [{ value: '', label: 'All categories' }, ...named(lists.categories)]
		},
		{
			name: 'missing',
			label: 'Missing files',
			choices: [
				{ value: '', label: 'Any files' },
				{ value: 'any', label: 'Something missing' },
				{ value: 'circular', label: 'Circular missing' },
				{ value: 'profile', label: 'Profile missing' },
				{ value: 'attendance', label: 'Attendance missing' },
				{ value: 'report', label: 'Report missing' }
			]
		}
	]);

	function choose(name: FilterName, value: string) {
		// The starting view needs nothing in the address.
		apply({ [name]: value && !(name === 'year' && value === thisYear) ? value : null });
	}

	function clear() {
		clearTimeout(pause);
		words = asked = '';
		apply({ q: null, ...Object.fromEntries(FILTERS.map((name) => [name, null])) });
	}
</script>

<search class={['toolbar', { opened }]}>
	<form
		class="inner"
		aria-label="Find events"
		onsubmit={(submit) => {
			submit.preventDefault();
			search(0);
		}}
	>
		<div class="first">
			<div class="words">
				<label for="{id}-q">Search</label>
				<input
					id="{id}-q"
					class="input"
					type="search"
					name="q"
					placeholder="Title, venue, faculty, club or file"
					maxlength="200"
					autocomplete="off"
					autocapitalize="none"
					spellcheck="false"
					enterkeyhint="search"
					bind:value={words}
					oninput={() => search(300)}
				/>
			</div>
			<div class="toggle">
				<Button
					icon={SlidersHorizontal}
					motion="grow"
					aria-expanded={opened}
					aria-controls="{id}-filters"
					onclick={() => (opened = !opened)}
				>
					Filters{#if active}&nbsp;({active}){/if}
				</Button>
			</div>
			<div class="more">
				<label for="{id}-scope">Whose events</label>
				<select
					id="{id}-scope"
					class="input"
					value={filters.all ? 'all' : ''}
					onchange={(event) => apply({ scope: event.currentTarget.value || null })}
				>
					<option value="">{me.is_hod ? `${me.department.code} events` : 'My events'}</option>
					<option value="all">All departments</option>
				</select>
			</div>
			<div class="more">
				<label for="{id}-sort">Sort by</label>
				<select
					id="{id}-sort"
					class="input"
					value={filters.sort}
					onchange={(event) =>
						apply({ sort: event.currentTarget.value === 'nearest' ? null : event.currentTarget.value })}
				>
					<option value="nearest">Nearest date</option>
					<option value="title">Title, A to Z</option>
					<option value="missing">Most files missing</option>
				</select>
			</div>
		</div>
		<div class="filters" id="{id}-filters">
			{#each selects as { name, label, choices } (name)}
				<div>
					<label for="{id}-{name}">{label}</label>
					<select
						id="{id}-{name}"
						class="input"
						value={filters[name]}
						onchange={(event) => choose(name, event.currentTarget.value)}
					>
						{#each choices as choice (choice.value)}
							<option value={choice.value}>{choice.label}</option>
						{/each}
					</select>
				</div>
			{/each}
		</div>
		<div class="last">
			<p role="status">
				{total} {total === 1 ? 'event' : 'events'}
				{filters.year === 'all' ? 'in all years' : `in ${academicYearName(Number(filters.year))}`}
			</p>
			{#if active || filters.q}
				<Button icon={FilterX} motion="tilt" variant="quiet" onclick={clear}>Clear filters</Button>
			{/if}
		</div>
	</form>
</search>

<style>
	.toolbar {
		display: block;
		position: sticky;
		inset-block-start: 0;
		z-index: 2;
		margin-block-start: 1.5rem;
		margin-inline: -0.75rem;
	}

	.inner {
		padding: 0.75rem;
		border-block: 1px solid var(--line);
		background: var(--page);
	}

	.first {
		display: flex;
		flex-wrap: wrap;
		align-items: end;
		gap: 0.75rem;
	}

	.words {
		flex: 2 1 14rem;
	}

	.more {
		flex: 1 1 9rem;
	}

	label {
		display: block;
		margin-block-end: 0.15rem;
		color: var(--text-quiet);
		font-size: 0.875rem;
		font-weight: 600;
	}

	.toggle {
		display: none;
	}

	.filters {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(8.5rem, 1fr));
		gap: 0.75rem;
		margin-block-start: 0.6rem;
	}

	.last {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		min-block-size: 44px;
		margin-block-end: -0.5rem;
	}

	@media (width < 800px) {
		.toggle {
			display: block;
		}

		.words {
			flex-basis: 9rem;
		}

		.toolbar:not(.opened) :is(.more, .filters) {
			display: none;
		}

		/* Opened, it is taller than the space it would leave for the list. */
		.toolbar.opened {
			position: static;
		}
	}
</style>
