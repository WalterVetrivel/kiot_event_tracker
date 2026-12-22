<script lang="ts">
	import CalendarDays from '@lucide/svelte/icons/calendar-days';
	import Search from '@lucide/svelte/icons/search';
	import UserRound from '@lucide/svelte/icons/user-round';
	import type { Component } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api, type EventInfo, type EventList, type Faculty } from '#lib/api.ts';
	import { dateRange } from '#lib/dates.ts';
	import { Dropdown } from '#lib/dropdown.svelte.ts';
	import { withQuery } from '#lib/links.ts';

	let { onleave }: { onleave?: () => void } = $props();

	interface Result {
		key: string;
		icon: Component;
		name: string;
		hint: string;
		href: string;
	}

	const id = $props.id();
	const asked = $derived(page.url.pathname === '/' ? (page.url.searchParams.get('q') ?? '') : '');
	// Shows the words of the results on the page, until the person types others.
	let words = $derived(asked);
	let input: HTMLInputElement;
	let events = $state.raw<EventInfo[]>([]);

	const wanted = $derived(words.trim());
	const people = $derived.by(() => {
		const parts = wanted.toLowerCase().split(/\s+/);
		const faculty: Faculty[] = page.data.lists?.faculty ?? [];
		return wanted
			? faculty.filter((person) => parts.every((part) => person.name.toLowerCase().includes(part)))
			: [];
	});
	const all = $derived(`/?${new URLSearchParams({ scope: 'all', year: 'all', q: wanted })}`);

	function eventHref(event: EventInfo) {
		// Opens over the page the person is on, when that page can show events.
		return page.route.id?.startsWith('/(app)/(events)')
			? withQuery(page.url, { event: event.id })
			: `/?event=${event.id}`;
	}

	const results = $derived<Result[]>([
		...people.slice(0, 3).map((person) => ({
			key: `person-${person.id}`,
			icon: UserRound,
			name: person.name,
			hint: `${person.is_hod ? 'HOD' : 'Faculty'}, ${person.department.name}`,
			href: `/people/${person.id}`
		})),
		...events.map((event) => ({
			key: `event-${event.id}`,
			icon: CalendarDays,
			name: event.title,
			hint: dateRange(event.start_date, event.end_date),
			href: eventHref(event)
		})),
		{ key: 'all', icon: Search, name: `See all events for “${wanted}”`, hint: '', href: all }
	]);

	const list = new Dropdown(
		() => (wanted ? results.length : 0),
		(index) => open(results[index].href)
	);

	function open(href: string) {
		clearTimeout(pause);
		list.close();
		goto(href, { reset: !href.includes('event=') });
		onleave?.();
	}

	// Typing waits for a short pause, so each letter is not a search of its own.
	let pause: ReturnType<typeof setTimeout> | undefined;
	$effect(() => () => clearTimeout(pause));
	function typed() {
		clearTimeout(pause);
		if (!wanted) {
			events = [];
			return list.close();
		}
		const query = wanted;
		pause = setTimeout(async () => {
			try {
				const found = await api<EventList>(
					`/events?${new URLSearchParams({ q: query, page_size: '5' })}`
				);
				if (query !== wanted || document.activeElement !== input) return;
				events = found.items;
				list.show();
			} catch {
				// Pressing Enter still opens the results page, which explains any problem.
			}
		}, 250);
	}

	export const focus = () => input.focus();
</script>

<search>
	<form
		onsubmit={(submit) => {
			submit.preventDefault();
			if (wanted) open(all);
			else if (asked) goto('/');
		}}
	>
		<div class="box" style:anchor-name="--{id}">
			<Search />
			<input
				bind:this={input}
				type="search"
				role="combobox"
				aria-label="Search events and people"
				placeholder="Search events or people"
				maxlength="200"
				autocomplete="off"
				autocapitalize="none"
				spellcheck="false"
				enterkeyhint="search"
				aria-autocomplete="list"
				aria-expanded={list.open}
				aria-controls={list.open ? `${id}-list` : undefined}
				aria-activedescendant={list.open && list.active >= 0
					? `${id}-${results[list.active]?.key}`
					: undefined}
				bind:value={words}
				oninput={typed}
				onkeydown={(event) => {
					if (wanted) list.keydown(event);
				}}
				onblur={() => list.close()}
			/>
		</div>
		<!-- Keeping the mouse press from moving focus keeps the list open. -->
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div
			class="dropdown"
			popover="manual"
			style:position-anchor="--{id}"
			onmousedown={(event) => event.preventDefault()}
			{@attach list.attach}
		>
			{#if list.open}
				<div role="listbox" id="{id}-list" aria-label="Suggestions">
					{#each results as result, index (result.key)}
						{const Icon = $derived(result.icon)}
						<!-- The keyboard reaches options through the input. -->
						<!-- svelte-ignore a11y_click_events_have_key_events, a11y_interactive_supports_focus -->
						<div
							role="option"
							id="{id}-{result.key}"
							class="option"
							aria-selected={index === list.active}
							data-active={index === list.active}
							onclick={() => open(result.href)}
						>
							<Icon />
							<span>{result.name} <span class="hint">{result.hint}</span></span>
						</div>
					{/each}
				</div>
			{/if}
		</div>
	</form>
</search>

<style>
	search {
		display: block;
	}

	.box {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		block-size: 40px;
		padding-inline: 0.75rem;
		border-radius: 10px;
		background: var(--panel);
		color: var(--text);

		&:has(:focus-visible) {
			outline: 3px solid var(--on-header);
			outline-offset: 2px;
		}
	}

	form :global(svg) {
		flex: none;
		inline-size: 1.15rem;
		block-size: 1.15rem;
		color: var(--text-quiet);
	}

	input {
		flex: 1;
		min-inline-size: 0;
		block-size: 100%;
		padding: 0;
		border: 0;
		background: none;
		color: inherit;
		outline: none;

		&::placeholder {
			color: var(--text-quiet);
			opacity: 1;
		}
	}
</style>
