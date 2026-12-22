<script lang="ts">
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head>
	<title>KIOT Event Tracker</title>
</svelte:head>

<h1>Welcome, {data.me.name}</h1>
<p>You are signed in. Your events will appear here next.</p>

<style>
	p {
		margin-block-start: 1rem;
	}
</style>
