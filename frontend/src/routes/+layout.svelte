<script lang="ts">
	import { page } from '$app/state';
	import '@fontsource-variable/nunito';
	import '@fontsource/poppins/latin-600.css';
	import '@fontsource/poppins/latin-700.css';
	import '../app.css';
	import favicon from '#lib/assets/favicon.png';
	import AssistantPanel from '#lib/components/assistant/AssistantPanel.svelte';
	import Header from '#lib/components/Header.svelte';
	import Toasts from '#lib/components/Toasts.svelte';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<Header me={data.me} />
<main>
	{#if data.problem}
		<p role="alert">{data.problem}</p>
	{/if}
	{@render children()}
</main>
{#if data.me && page.route.id?.startsWith('/(app)')}
	<AssistantPanel me={data.me} />
{/if}
<Toasts />

<style>
	[role='alert'] {
		margin-block-end: 1.5rem;
		color: var(--alert);
		font-weight: 700;
	}

	main {
		max-inline-size: 72rem;
		margin-inline: auto;
		padding: 2rem clamp(1rem, 4vw, 2rem) 4rem;
	}
</style>
