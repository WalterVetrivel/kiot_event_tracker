<script lang="ts">
	import EventModal from '#lib/components/events/EventModal.svelte';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();
</script>

{@render children()}
<EventModal event={data.event} problem={data.eventProblem} me={data.me} lists={data.lists} />
