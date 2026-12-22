<script lang="ts">
	import CircleCheck from '@lucide/svelte/icons/circle-check';
	import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
	import X from '@lucide/svelte/icons/x';
	import { toasts } from '#lib/toasts.svelte.ts';
	import Button from './Button.svelte';

	const SHOWN_FOR = 6000;

	let region: HTMLElement;
	let modalOpen = $state(false);
	let paused = $state(false);
	let spoken = $state('');
	let cameFrom: HTMLElement | null = null;
	const announced = new Set<number>();

	// A message shown behind a modal would be missed, so it waits until the modal closes.
	const visible = $derived(modalOpen ? [] : toasts.list);

	function checkModals() {
		modalOpen = document.querySelector('dialog:modal') !== null;
	}

	$effect(() => {
		const watch = new MutationObserver(checkModals);
		watch.observe(document.body, { subtree: true, attributeFilter: ['open'] });
		checkModals();
		return () => watch.disconnect();
	});

	$effect(() => {
		const isOpen = region.matches(':popover-open');
		if (visible.length && !isOpen) region.showPopover();
		else if (!visible.length && isOpen) region.hidePopover();

		for (const toast of visible) {
			if (announced.has(toast.id)) continue;
			announced.add(toast.id);
			if (document.ariaNotify) document.ariaNotify(toast.text);
			else spoken = toast.text;
		}
	});

	// Problems stay until they are closed. Others leave by themselves, one at a time.
	$effect(() => {
		const next = visible.find((toast) => toast.kind === 'done');
		if (!next || paused) return;
		const timer = setTimeout(() => toasts.remove(next.id), SHOWN_FOR);
		return () => clearTimeout(timer);
	});

	function close(id: number, event: MouseEvent) {
		const hadFocus = region.contains(document.activeElement);
		const others = [...region.querySelectorAll('button')].filter(
			(button) => button !== event.currentTarget
		);
		toasts.remove(id);
		if (hadFocus) (others[0] ?? cameFrom)?.focus();
	}
</script>

<div
	bind:this={region}
	class="toasts"
	role="region"
	aria-label="Notifications"
	popover="manual"
	onpointerenter={() => (paused = true)}
	onpointerleave={() => (paused = false)}
	onfocusin={(event) => {
		paused = true;
		if (event.relatedTarget instanceof HTMLElement && !region.contains(event.relatedTarget)) {
			cameFrom = event.relatedTarget;
		}
	}}
	onfocusout={() => (paused = false)}
>
	{#each visible as toast (toast.id)}
		<div class={['toast', toast.kind]}>
			{#if toast.kind === 'done'}<CircleCheck />{:else}<TriangleAlert />{/if}
			<p>{toast.text}</p>
			<Button
				icon={X}
				motion="turn"
				variant="quiet"
				label="Close message"
				onclick={(event) => close(toast.id, event)}
			/>
		</div>
	{/each}
</div>
<div class="visually-hidden" aria-live="polite">{spoken}</div>

<style>
	.toasts {
		position: fixed;
		inset: auto 1rem 1rem auto;
		inline-size: min(24rem, calc(100vw - 2rem));
		margin: 0;
		padding: 0;
		border: 0;
		background: none;
		overflow: visible;

		&:popover-open {
			display: grid;
			gap: 0.75rem;
		}
	}

	.toast {
		display: grid;
		grid-template-columns: auto 1fr auto;
		align-items: center;
		gap: 0.75rem;
		padding: 0.5rem 0.5rem 0.5rem 1rem;
		border: 1px solid var(--line);
		border-radius: 12px;
		background: var(--panel);
		color: var(--text);
		box-shadow: var(--shadow);
		animation: appear 200ms ease-out;

		& > :global(svg) {
			color: var(--link);
		}

		&.problem {
			border-color: var(--alert);

			& > :global(svg) {
				color: var(--alert);
			}
		}

		p {
			overflow-wrap: anywhere;
		}

		@media (prefers-reduced-motion: no-preference) {
			animation-name: appear, rise;
		}
	}

	@keyframes appear {
		from {
			opacity: 0;
		}
	}

	@keyframes rise {
		from {
			translate: 0 12px;
		}
	}
</style>
