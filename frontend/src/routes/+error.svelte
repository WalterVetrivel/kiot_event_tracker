<script lang="ts">
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import { page } from '$app/state';
	import Button from '#lib/components/Button.svelte';
</script>

<svelte:head>
	<title>Problem | KIOT Event Tracker</title>
</svelte:head>

<h1>This page could not be shown</h1>
<p>{page.error?.message}</p>
<div>
	<Button icon={RefreshCw} motion="turn" onclick={() => location.reload()}>Try again</Button>
	<a href="/">Go to your events</a>
</div>

<style>
	p {
		margin-block: 1rem;
	}

	div {
		display: flex;
		align-items: center;
		gap: 1.5rem;
	}
</style>
