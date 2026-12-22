<script lang="ts">
	import type { Choice } from '#lib/api.ts';

	let { person }: { person: Choice } = $props();
</script>

<a href="/people/{person.id}" title="See the events of {person.name}">{person.name}</a>

<style>
	a {
		font-weight: 700;
		text-decoration-color: transparent;
		text-underline-offset: 3px;
		transition: text-decoration-color 150ms ease-out;

		&:is(:hover, :focus-visible) {
			text-decoration-color: currentColor;
		}
	}
</style>
