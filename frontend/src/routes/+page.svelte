<script lang="ts">
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head>
	<title>KIOT Event Tracker</title>
</svelte:head>

<main>
	<h1>KIOT Event Tracker</h1>
	{#if data.connected}
		<p>The app is running. Sign-in and events come next.</p>
	{:else}
		<p role="alert">The app server is not answering. Run start.ps1 again, then reload this page.</p>
	{/if}
</main>

<style>
	:global(:root) {
		color-scheme: light dark;
	}

	main {
		max-inline-size: 40rem;
		margin-inline: auto;
		padding: 3rem 1rem;
		font-family: system-ui, sans-serif;
	}
</style>
