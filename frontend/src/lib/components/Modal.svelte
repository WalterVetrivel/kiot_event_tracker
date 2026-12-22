<script lang="ts">
	import X from '@lucide/svelte/icons/x';
	import { untrack, type Snippet } from 'svelte';
	import Button from './Button.svelte';

	interface Props {
		open: boolean;
		title: string;
		/** Forms turn this off, so a stray click outside cannot lose what was typed. */
		closeOnOutsideClick?: boolean;
		wide?: boolean;
		children: Snippet;
		actions?: Snippet;
	}

	let {
		open = $bindable(),
		title,
		closeOnOutsideClick = true,
		wide = false,
		children,
		actions
	}: Props = $props();

	const titleId = $props.id();
	let dialog: HTMLDialogElement;
	let heading: HTMLElement;

	$effect(() => {
		if (open && !dialog.open) dialog.showModal();
		else if (!open && dialog.open) dialog.close();
	});

	// When the content changes to another step, focus follows it, as if a new modal opened.
	let lastTitle = untrack(() => title);
	$effect(() => {
		if (title === lastTitle) return;
		lastTitle = title;
		if (dialog.open) heading.focus();
	});

	/** For browsers that do not know the closedby attribute. */
	function closeFromOutside(event: MouseEvent) {
		if ('closedBy' in HTMLDialogElement.prototype || !closeOnOutsideClick) return;
		if (event.target !== dialog) return;
		const box = dialog.getBoundingClientRect();
		const inside =
			event.clientX >= box.left &&
			event.clientX <= box.right &&
			event.clientY >= box.top &&
			event.clientY <= box.bottom;
		if (!inside) dialog.close();
	}
</script>

<!-- The keyboard already closes a dialog with Esc, so the click is only an extra. -->
<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog
	bind:this={dialog}
	class={{ wide }}
	aria-labelledby={titleId}
	closedby={closeOnOutsideClick ? 'any' : 'closerequest'}
	onclose={() => (open = false)}
	onclick={closeFromOutside}
>
	<div class="top">
		<!-- Focus starts at the title, so the first Tab reaches the first control. -->
		<!-- svelte-ignore a11y_autofocus -->
		<h1 bind:this={heading} id={titleId} tabindex="-1" autofocus>{title}</h1>
		<Button icon={X} motion="turn" variant="quiet" label="Close" onclick={() => (open = false)} />
	</div>
	<div class="content">
		{@render children()}
	</div>
	{#if actions}
		<div class="actions">
			{@render actions()}
		</div>
	{/if}
</dialog>

<style>
	dialog {
		inline-size: min(40rem, calc(100vw - 2rem));
		max-block-size: calc(100dvh - 2rem);
		padding: 0;
		border: 1px solid var(--line);
		border-radius: 14px;
		background: var(--panel);
		color: var(--text);
		box-shadow: var(--shadow);
		opacity: 0;
		transition-property: opacity, translate, display, overlay;
		transition-duration: 220ms;
		transition-timing-function: ease-out;
		transition-behavior: allow-discrete;

		&[open] {
			display: flex;
			flex-direction: column;
			opacity: 1;

			@starting-style {
				opacity: 0;
			}
		}

		&.wide {
			inline-size: min(60rem, calc(100vw - 2rem));
		}

		&:modal {
			overscroll-behavior: contain;
		}

		&::backdrop {
			overflow: hidden;
			overscroll-behavior: contain;
			background: rgb(10 16 45 / 0);
			transition-property: background-color, display, overlay;
			transition-duration: 220ms;
			transition-behavior: allow-discrete;
		}

		&[open]::backdrop {
			background: rgb(10 16 45 / 0.55);

			@starting-style {
				background: rgb(10 16 45 / 0);
			}
		}
	}

	.top {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 1rem 1rem 0.5rem 1.5rem;

		h1 {
			font-size: 1.375rem;
			overflow-wrap: anywhere;
			outline: none;
		}
	}

	.content {
		overflow-y: auto;
		overscroll-behavior: contain;
		padding: 0.5rem 1.5rem 1.5rem;
	}

	.actions {
		display: flex;
		flex-wrap: wrap;
		justify-content: flex-end;
		gap: 0.75rem;
		padding: 1rem 1.5rem;
		border-block-start: 1px solid var(--line);
	}

	/* A bottom drawer on phones */
	@media (width < 640px) {
		dialog,
		dialog.wide {
			inline-size: 100%;
			max-inline-size: none;
			max-block-size: 90dvh;
			margin-block-end: 0;
			margin-inline: 0;
			border-inline: 0;
			border-block-end: 0;
			border-end-start-radius: 0;
			border-end-end-radius: 0;
		}

		.actions {
			justify-content: stretch;
			padding-block-end: max(1rem, env(safe-area-inset-bottom));

			& > :global(*) {
				flex: 1 1 auto;
			}
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		dialog {
			--from: 0 16px;
			translate: var(--from);

			&[open] {
				translate: none;

				@starting-style {
					translate: var(--from);
				}
			}

			@media (width < 640px) {
				--from: 0 100%;
			}
		}
	}

	@media (prefers-reduced-motion: reduce) {
		dialog,
		dialog::backdrop {
			transition-duration: 100ms;
		}
	}
</style>
