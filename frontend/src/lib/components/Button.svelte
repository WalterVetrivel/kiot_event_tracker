<script lang="ts" module>
	import type { Component, Snippet } from 'svelte';
	import type { HTMLButtonAttributes } from 'svelte/elements';

	export type Motion = 'turn' | 'forward' | 'back' | 'up' | 'down' | 'tilt' | 'grow' | 'lid';

	interface Shared extends Omit<HTMLButtonAttributes, 'children' | 'aria-label' | 'title'> {
		icon: Component;
		/** The small movement the icon makes on hover and keyboard focus. */
		motion?: Motion;
		variant?: 'main' | 'standard' | 'quiet' | 'alert' | 'header';
		/** On phones, shows only the icon. The words are still spoken. */
		iconOnlyOnPhones?: boolean;
		progress?: 'idle' | 'working' | 'done';
		/** What to say while working, such as "Saving". */
		workingText?: string;
	}

	/** A button has visible words, or a label that is spoken and shown as a tooltip. */
	export type ButtonProps = Shared &
		({ children: Snippet; label?: never } | { label: string; children?: never });
</script>

<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import LoaderCircle from '@lucide/svelte/icons/loader-circle';

	let {
		icon,
		motion,
		variant = 'standard',
		iconOnlyOnPhones = false,
		progress = 'idle',
		workingText = 'Working',
		children,
		label,
		type = 'button',
		onclick,
		...rest
	}: ButtonProps = $props();

	const tooltipId = $props.id();
	// Chrome and Edge can place the tooltip themselves. Other browsers use their own.
	const canPlaceTooltip =
		'interestForElement' in HTMLButtonElement.prototype &&
		CSS.supports('position-area', 'block-end');

	const Icon = $derived(
		progress === 'working' ? LoaderCircle : progress === 'done' ? Check : icon
	);
	const working = $derived(progress === 'working');
</script>

<button
	{...rest}
	{type}
	class={['button', variant, { square: label, shrinks: iconOnlyOnPhones }]}
	data-motion={progress === 'idle' ? motion : undefined}
	data-progress={progress}
	aria-label={label}
	aria-disabled={working || undefined}
	title={label && !canPlaceTooltip ? label : undefined}
	interestfor={label && canPlaceTooltip ? tooltipId : undefined}
	onclick={(event) => {
		// Stays focusable while working, but ignores a second press.
		if (working) event.preventDefault();
		else onclick?.(event);
	}}
>
	<Icon />
	{#if children}
		<span>{#if working}{workingText}{:else}{@render children()}{/if}</span>
	{/if}
</button>
{#if label && canPlaceTooltip}
	<!-- Repeats the button's name, so it needs no extra description. -->
	<div popover="hint" id={tooltipId} class="tooltip">{label}</div>
{/if}

<style>
	.button {
		--button-text: var(--link);
		--button-fill: transparent;
		--button-fill-hover: var(--link-tint);
		--button-line: var(--link);

		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		min-block-size: 44px;
		padding: 0.5rem 1rem;
		border: 1px solid var(--button-line);
		border-radius: 10px;
		background: var(--button-fill);
		color: var(--button-text);
		font-weight: 700;
		line-height: 1.2;
		cursor: pointer;
		transition:
			background-color 150ms ease-out,
			box-shadow 150ms ease-out;
	}

	.main {
		--button-text: var(--on-action);
		--button-fill: var(--action);
		--button-fill-hover: var(--action-hover);
		--button-line: transparent;
	}

	.quiet {
		--button-line: transparent;
	}

	.alert {
		--button-text: var(--alert);
		--button-fill-hover: var(--alert-tint);
		--button-line: var(--alert);
	}

	.header {
		--button-text: var(--on-header);
		--button-fill-hover: var(--header-hover);
		--button-line: transparent;

		&:focus-visible {
			outline-color: var(--on-header);
			outline-offset: 0;
		}
	}

	.square {
		inline-size: 44px;
		padding: 0;
	}

	@media (width < 640px) {
		.shrinks {
			inline-size: 44px;
			padding: 0;

			span {
				position: absolute;
				inline-size: 1px;
				block-size: 1px;
				overflow: hidden;
				clip-path: inset(50%);
			}
		}
	}

	.button :global(svg) {
		flex: none;
		inline-size: 1.25em;
		block-size: 1.25em;
		overflow: visible;
	}

	.button:disabled {
		opacity: 0.55;
		cursor: not-allowed;
	}

	.button[aria-disabled] {
		cursor: progress;
	}

	@media (hover: hover) {
		.button:hover:not(:disabled, [aria-disabled]) {
			background: var(--button-fill-hover);
			box-shadow: 0 3px 10px rgb(0 0 0 / 0.22);
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		.button {
			transition:
				background-color 150ms ease-out,
				box-shadow 150ms ease-out,
				scale 120ms ease-out;

			&:active:not(:disabled, [aria-disabled]) {
				scale: 0.97;
			}

			& :global(:is(svg, .lid)) {
				transition:
					translate 220ms ease-out,
					rotate 220ms ease-out,
					scale 220ms ease-out;
			}

			& :global(.lid) {
				transform-origin: 3px 6px;
			}
		}

		.button[data-motion='turn']:is(:hover, :focus-visible):not(:disabled) :global(svg) {
			rotate: 90deg;
		}
		.button[data-motion='forward']:is(:hover, :focus-visible):not(:disabled) :global(svg) {
			translate: 3px 0;
		}
		.button[data-motion='back']:is(:hover, :focus-visible):not(:disabled) :global(svg) {
			translate: -3px 0;
		}
		.button[data-motion='up']:is(:hover, :focus-visible):not(:disabled) :global(svg) {
			translate: 0 -3px;
		}
		.button[data-motion='down']:is(:hover, :focus-visible):not(:disabled) :global(svg) {
			translate: 0 3px;
		}
		.button[data-motion='tilt']:is(:hover, :focus-visible):not(:disabled) :global(svg) {
			rotate: -12deg;
		}
		.button[data-motion='grow']:is(:hover, :focus-visible):not(:disabled) :global(svg) {
			scale: 1.15;
		}
		.button[data-motion='lid']:is(:hover, :focus-visible):not(:disabled) :global(.lid) {
			rotate: -18deg;
			translate: 0 -2px;
		}

		.button[data-progress='working'] :global(svg) {
			animation: spin 1s linear infinite;
		}
	}

	@keyframes spin {
		to {
			rotate: 1turn;
		}
	}

	.tooltip {
		position-area: block-end;
		position-try-fallbacks: flip-block;
		inset: auto;
		margin: 6px;
		padding: 0.25rem 0.6rem;
		border: 0;
		border-radius: 6px;
		background: var(--text);
		color: var(--page);
		font-size: 0.875rem;
		font-weight: 600;
	}
</style>
