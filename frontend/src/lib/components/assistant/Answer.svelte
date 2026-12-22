<script lang="ts">
	import type { Citation } from '#lib/api.ts';
	import { parts, type Piece } from '#lib/assistant.svelte.ts';
	import Source from './Source.svelte';

	let { text, citations = [] }: { text: string; citations?: Citation[] } = $props();

	const blocks = $derived(parts(text, citations));
</script>

{#snippet line(pieces: Piece[])}
	{#each pieces as piece, i (i)}
		{#if 'cite' in piece}<Source source={piece.cite} />
		{:else if piece.bold}<strong>{piece.text}</strong>
		{:else}{piece.text}{/if}
	{/each}
{/snippet}

<div class="answer">
	{#each blocks as { kind, lines }, i (i)}
		{#if kind === 'text'}
			<p>
				{#each lines as pieces, j (j)}{#if j}<br />{/if}{@render line(pieces)}{/each}
			</p>
		{:else}
			<svelte:element this={kind === 'list' ? 'ul' : 'ol'}>
				{#each lines as pieces, j (j)}<li>{@render line(pieces)}</li>{/each}
			</svelte:element>
		{/if}
	{/each}
</div>

<style>
	.answer {
		display: grid;
		gap: 0.6rem;
		overflow-wrap: anywhere;
	}

	ul,
	ol {
		display: grid;
		gap: 0.3rem;
		margin: 0;
		padding-inline-start: 1.35rem;
	}
</style>
