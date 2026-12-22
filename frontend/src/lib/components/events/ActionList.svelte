<script lang="ts">
	import ChevronDown from '@lucide/svelte/icons/chevron-down';
	import { untrack, type Snippet } from 'svelte';

	/** Events that wait for someone. It can be closed, and stays closed until it is opened again. */
	let { title, count, children }: { title: string; count: number; children: Snippet } = $props();

	const id = $props.id();
	const key = `closed: ${untrack(() => title)}`;
	let open = $state(localStorage.getItem(key) === null);

	function toggle() {
		open = !open;
		if (open) localStorage.removeItem(key);
		else localStorage.setItem(key, 'yes');
	}
</script>

<section aria-labelledby="{id}-title">
	<h2>
		<button type="button" aria-expanded={open} aria-controls="{id}-list" onclick={toggle}>
			<span id="{id}-title">{title} <span class="count">{count}</span></span>
			<ChevronDown />
		</button>
	</h2>
	<ul id="{id}-list" hidden={!open}>{@render children()}</ul>
</section>

<style>
	section {
		margin-block-start: 1.5rem;
		border: 1px solid var(--line);
		border-radius: 12px;
	}

	h2 {
		font-size: 1.1875rem;
	}

	button {
		display: flex;
		align-items: center;
		justify-content: space-between;
		inline-size: 100%;
		min-block-size: 56px;
		padding: 0.5rem 1.25rem;
		border: 0;
		border-radius: 12px;
		background: none;
		color: inherit;
		text-align: start;
		cursor: pointer;

		&:focus-visible {
			outline-offset: -3px;
		}

		& :global(svg) {
			color: var(--link);
		}

		&[aria-expanded='true'] :global(svg) {
			rotate: -180deg;
		}
	}

	.count {
		display: inline-block;
		min-inline-size: 1.75rem;
		margin-inline-start: 0.35rem;
		padding-inline: 0.5rem;
		border-radius: 8px;
		background: var(--action);
		color: var(--on-action);
		font-size: 1rem;
		line-height: 1.75rem;
		text-align: center;
	}

	ul {
		margin: 0;
		padding: 0 1.25rem 0.5rem;
		list-style: none;
	}

	@media (hover: hover) {
		button:hover {
			background: var(--link-tint);
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		button :global(svg) {
			transition: rotate 220ms ease-out;
		}
	}
</style>
