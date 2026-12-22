<script lang="ts">
	import EventSection from '#lib/components/events/EventSection.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const person = $derived(data.person);
	const department = $derived(data.lists.departments.find((d) => d.id === person.department.id));
</script>

<svelte:head>
	<title>{person.name} | KIOT Event Tracker</title>
</svelte:head>

<h1>{person.name}</h1>
<p class="hint">
	{person.is_hod ? 'HOD' : 'Faculty'}, {department?.full_name ?? person.department.name}
</p>
{#key person.id}
	<EventSection title="In-charge of" {...data.leading} empty="Not the in-charge of any event." />
	<EventSection title="Team member of" {...data.helping} empty="Not a team member of any event." />
{/key}

<style>
	h1 + p {
		margin-block-start: 0.35rem;
	}
</style>
