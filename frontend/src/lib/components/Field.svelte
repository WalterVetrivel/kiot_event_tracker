<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Control {
		id: string;
		'aria-describedby': string | undefined;
		'aria-invalid': 'true' | 'false';
	}

	interface Props {
		label: string;
		error?: string;
		hint?: string;
		optional?: boolean;
		control: Snippet<[Control]>;
	}

	let { label, error, hint, optional = false, control }: Props = $props();

	const id = $props.id();
	const describedBy = $derived(
		[hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined
	);
</script>

<div class="field">
	<label for={id}>{label}{#if optional}<span class="hint">&nbsp;(optional)</span>{/if}</label>
	{@render control({
		id,
		'aria-describedby': describedBy,
		'aria-invalid': error ? 'true' : 'false'
	})}
	{#if hint}<p class="hint" id="{id}-hint">{hint}</p>{/if}
	{#if error}<p class="problem" id="{id}-error">{error}</p>{/if}
</div>

<style>
	.field {
		display: grid;
		gap: 0.35rem;
		align-content: start;
	}

	label {
		font-weight: 700;

		.hint {
			font-weight: 400;
		}
	}
</style>
