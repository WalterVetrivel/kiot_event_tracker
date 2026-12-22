<script lang="ts">
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head>
	<title>KIOT Event Tracker</title>
</svelte:head>

<h1>Welcome</h1>
{#if data.connected}
	<p>The app is running. Sign-in and events come next.</p>
	<p><a href="/style-guide">See the colours, buttons and messages</a></p>
{:else}
	<p role="alert">The app server is not answering. Run start.ps1 again, then reload this page.</p>
{/if}

<style>
	p {
		margin-block-start: 1rem;
	}
</style>
