<script lang="ts">
	import Moon from '@lucide/svelte/icons/moon';
	import Sun from '@lucide/svelte/icons/sun';
	import { theme } from '#lib/theme.svelte.ts';
	import Button from './Button.svelte';

	const isDark = $derived(theme.current === 'dark');
</script>

<svelte:window onstorage={() => theme.reload()} />

<Button
	icon={isDark ? Sun : Moon}
	motion="turn"
	variant="header"
	label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
	onclick={() => theme.toggle()}
/>
