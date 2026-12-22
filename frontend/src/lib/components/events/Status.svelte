<script lang="ts">
	import CalendarClock from '@lucide/svelte/icons/calendar-clock';
	import CircleCheck from '@lucide/svelte/icons/circle-check';
	import CirclePlay from '@lucide/svelte/icons/circle-play';
	import Hourglass from '@lucide/svelte/icons/hourglass';
	import Trash2 from '@lucide/svelte/icons/trash-2';
	import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
	import Undo2 from '@lucide/svelte/icons/undo-2';
	import type { EventInfo } from '#lib/api.ts';
	import { FILE_TYPES, list, lowerFirst, missingFiles, eventState } from '#lib/wording.ts';

	/** Colour is never the only sign: each state also has its own icon and words. */
	let { event, deleted = false }: { event: EventInfo; deleted?: boolean } = $props();

	const LOOKS = {
		'Waiting for approval': { icon: Hourglass, kind: 'waiting' },
		'Sent back': { icon: Undo2, kind: 'missing' },
		Upcoming: { icon: CalendarClock, kind: 'upcoming' },
		'On now': { icon: CirclePlay, kind: 'upcoming' },
		Completed: { icon: CircleCheck, kind: 'complete' },
		Deleted: { icon: Trash2, kind: 'waiting' }
	};

	const state = $derived(deleted ? 'Deleted' : eventState(event));
	const look = $derived(LOOKS[state]);
	const Icon = $derived(look.icon);
	const missing = $derived(
		event.state === 'approved' && !deleted
			? missingFiles(event).map((type) => lowerFirst(FILE_TYPES[type]))
			: []
	);
</script>

<span class="chip" data-kind={look.kind}><Icon /> {state}</span>
{#if missing.length}
	<span class="chip" data-kind="missing"><TriangleAlert /> Missing: {list(missing)}</span>
{/if}

<style>
	.chip {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		padding: 0.15rem 0.6rem;
		border: var(--edge, 1px solid transparent);
		border-width: 1px;
		border-radius: 8px;
		background: color-mix(in srgb, var(--fill) 20%, var(--page));
		color: var(--text);
		font-size: 0.875rem;
		font-weight: 700;

		& :global(svg) {
			flex: none;
			inline-size: 1rem;
			block-size: 1rem;
			color: var(--ink);
		}
	}
</style>
