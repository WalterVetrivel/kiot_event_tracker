<script lang="ts">
	import CalendarDays from '@lucide/svelte/icons/calendar-days';
	import FileText from '@lucide/svelte/icons/file-text';
	import { page } from '$app/state';
	import type { Citation } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import { withQuery } from '#lib/links.ts';

	let { source }: { source: Citation } = $props();

	const id = $props.id();
	let popover: HTMLElement;
</script>

<button type="button" popovertarget={id} aria-label="Source {source.n}: {source.title}">
	{source.n}
</button>
<span bind:this={popover} {id} popover="auto" role="group" aria-label="Source {source.n}">
	<strong>{source.title}</strong>
	<span class="links">
		<a
			href={withQuery(page.url, { event: source.event_id })}
			data-sveltekit-reset="false"
			onclick={() => {
				popover.hidePopover();
				// The drawer would cover the event.
				if (!assistant.wide) assistant.show(false);
			}}
		>
			<CalendarDays /> Open event
		</a>
		{#if source.document_id}
			<a
				href="/api/documents/{source.document_id}/file{source.page ? `#page=${source.page}` : ''}"
				target="_blank"
				rel="noopener"
			>
				<FileText /> Open file{source.page ? `, page ${source.page}` : ''}
				<span class="visually-hidden">(new tab)</span>
			</a>
		{/if}
	</span>
	{#if source.text}<q>{source.text}</q>{/if}
</span>

<style>
	button {
		position: relative;
		min-inline-size: 1.5rem;
		block-size: 1.5rem;
		margin-inline: 1px;
		padding: 0 0.3rem;
		border: 1px solid var(--link);
		border-radius: 6px;
		background: var(--link-tint);
		color: var(--link);
		font-size: 0.8125rem;
		font-weight: 700;
		line-height: 1;
		cursor: pointer;

		@media (hover: hover) {
			&:hover {
				background: var(--link);
				color: var(--page);
			}
		}
	}

	[popover] {
		inline-size: min(21rem, calc(100vw - 2rem));
		max-block-size: min(24rem, 70dvh);
		padding: 1rem;
		border: 1px solid var(--control-line);
		border-radius: 12px;
		background: var(--panel);
		color: var(--text);
		box-shadow: var(--shadow);
		overflow-y: auto;
		overscroll-behavior: contain;

		&:popover-open {
			display: grid;
			gap: 0.25rem;
		}

		@supports (position-area: block-end) {
			inset: auto;
			margin: 6px;
			position-area: block-end span-all;
			position-try-fallbacks: flip-block;
		}
	}

	q {
		white-space: pre-line;
		font-size: 0.875rem;
	}

	.links {
		display: flex;
		flex-wrap: wrap;
		gap: 0 1.25rem;
	}

	a {
		display: flex;
		align-items: center;
		gap: 0.35rem;
		min-block-size: 44px;
		font-weight: 700;

		& :global(svg) {
			inline-size: 1.1rem;
			block-size: 1.1rem;
		}
	}
</style>
