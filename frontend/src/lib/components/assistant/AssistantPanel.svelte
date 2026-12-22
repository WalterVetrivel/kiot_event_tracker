<script lang="ts">
	import MessageCircle from '@lucide/svelte/icons/message-circle';
	import type { Me } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import Button from '../Button.svelte';
	import Chat from './Chat.svelte';

	let { me }: { me: Me } = $props();

	const titleId = $props.id();
	let dialog = $state<HTMLDialogElement>();

	$effect(() => {
		if (assistant.open) assistant.load(me.id);
	});

	$effect(() => {
		if (!dialog) return;
		if (assistant.open && !dialog.open) {
			dialog.showModal();
			dialog.querySelector('h2')?.focus();
		}
		else if (!assistant.open && dialog.open) dialog.close();
	});

	/** For browsers that do not know the closedby attribute. */
	function closeFromOutside(event: MouseEvent) {
		if ('closedBy' in HTMLDialogElement.prototype || event.target !== dialog) return;
		if (event.clientX < dialog!.getBoundingClientRect().left) assistant.show(false);
	}
</script>

{#snippet chat()}
	<Chat {me} {titleId} onclose={() => assistant.show(false)} />
{/snippet}

{#if assistant.wide}
	{#if assistant.open}
		<aside class="assistant beside" aria-labelledby={titleId}>{@render chat()}</aside>
	{/if}
{:else}
	<div class="opener">
		<Button
			icon={MessageCircle}
			motion="tilt"
			variant="main"
			label="Open assistant"
			onclick={() => assistant.show()}
		/>
	</div>
	<!-- The keyboard already closes a dialog with Esc, so the click is only an extra. -->
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
	<dialog
		bind:this={dialog}
		class="assistant"
		aria-labelledby={titleId}
		closedby="any"
		onclose={() => assistant.show(false)}
		onclick={closeFromOutside}
	>
		{#if assistant.open}{@render chat()}{/if}
	</dialog>
{/if}

<style>
	.assistant {
		background: var(--panel);
		color: var(--text);
	}

	aside {
		position: fixed;
		inset: var(--bar) 0 0 auto;
		z-index: 2;
		inline-size: var(--assistant);
		border-inline-start: 1px solid var(--line);
	}

	dialog {
		inset: 0 0 0 auto;
		inline-size: min(26rem, 100vw);
		max-inline-size: none;
		block-size: 100dvh;
		max-block-size: none;
		margin: 0;
		padding: 0;
		border: 0;
		box-shadow: var(--shadow);
		overscroll-behavior: contain;
		transition-property: translate, opacity, display, overlay;
		transition-duration: 220ms;
		transition-timing-function: ease-out;
		transition-behavior: allow-discrete;

		&::backdrop {
			background: rgb(10 16 45 / 0.55);
		}
	}

	.opener {
		display: none;
	}

	/* The top bar has no room for this button on phones. */
	@media (width < 640px) {
		.opener {
			position: fixed;
			inset: auto 1rem max(1rem, env(safe-area-inset-bottom)) auto;
			z-index: 2;
			display: block;
			border-radius: 50%;
			box-shadow: var(--shadow);

			& :global(.button) {
				inline-size: 56px;
				block-size: 56px;
				border-radius: 50%;
				font-size: 1.2rem;
			}
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		dialog {
			translate: 100% 0;

			&[open] {
				translate: none;

				@starting-style {
					translate: 100% 0;
				}
			}
		}
	}
</style>
