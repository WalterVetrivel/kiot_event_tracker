<script lang="ts">
	import '@fontsource-variable/nunito';
	import '../app.css';
	import favicon from '#lib/assets/favicon.png';
	import Header from '#lib/components/Header.svelte';
	import Toasts from '#lib/components/Toasts.svelte';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<Header />
<main>
	{@render children()}
</main>
<Toasts />

<style>
	main {
		max-inline-size: 72rem;
		margin-inline: auto;
		padding: 2rem clamp(1rem, 4vw, 2rem) 4rem;
	}
</style>
