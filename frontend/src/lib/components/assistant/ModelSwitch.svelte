<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import Cloud from '@lucide/svelte/icons/cloud';
	import Laptop from '@lucide/svelte/icons/laptop';
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import type { AiStatus } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import Button from '../Button.svelte';

	let { status }: { status: AiStatus } = $props();

	const id = $props.id();
	let checking = $state(false);

	const sides = $derived([
		{ mode: 'groq', name: 'Groq', icon: Cloud, ...status.groq },
		{ mode: 'ollama', name: 'Ollama', icon: Laptop, ...status.ollama }
	] as const);
	const chosen = $derived(sides.find((side) => side.mode === status.mode)!);
	const other = $derived(sides.find((side) => side.mode !== status.mode)!);
	const model = $derived(status.local_model ?? status.ollama.models[0] ?? null);

	async function checkAgain() {
		checking = true;
		await assistant.check();
		checking = false;
	}
</script>

<div class="switch">
	<fieldset>
		<legend class="visually-hidden">Which AI model answers</legend>
		{#each sides as { mode, name, icon: Icon, ready } (mode)}
			<label class={{ off: !ready }}>
				<input
					type="radio"
					name="{id}-mode"
					value={mode}
					checked={status.mode === mode}
					disabled={!ready && status.mode !== mode}
					onchange={() => assistant.use(mode, mode === 'ollama' ? model : null)}
				/>
				{#if status.mode === mode}<Check />{:else}<Icon />{/if}
				{name}
			</label>
		{/each}
	</fieldset>
	{#if status.mode === 'ollama' && status.ollama.models.length}
		<label class="visually-hidden" for="{id}-model">Model on this laptop</label>
		<select
			id="{id}-model"
			class="input"
			value={model}
			onchange={(event) => assistant.use('ollama', event.currentTarget.value)}
		>
			{#each status.ollama.models as name (name)}<option>{name}</option>{/each}
		</select>
	{/if}
	{#if chosen.problem}
		<p class="problem">{chosen.problem}</p>
		{@render again()}
	{:else}
		<p class="hint">
			{status.mode === 'groq'
				? 'Text from files is sent to Groq, except attendance sheets.'
				: 'Nothing leaves this laptop.'}
		</p>
	{/if}
	{#if other.problem}
		<details>
			<summary>Why is {other.name} not available?</summary>
			<p>{other.problem}</p>
			{#if !chosen.problem}{@render again()}{/if}
		</details>
	{/if}
</div>

{#snippet again()}
	<div>
		<Button
			icon={RefreshCw}
			motion="turn"
			variant="quiet"
			progress={checking ? 'working' : 'idle'}
			workingText="Checking"
			onclick={checkAgain}
		>
			Check again
		</Button>
	</div>
{/snippet}


<style>
	.switch {
		display: grid;
		gap: 0.5rem;
	}

	fieldset {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 4px;
		margin: 0;
		padding: 4px;
		border: 1px solid var(--control-line);
		border-radius: 12px;

		label {
			position: relative;
			display: flex;
			align-items: center;
			justify-content: center;
			gap: 0.4rem;
			min-block-size: 40px;
			border-radius: 8px;
			font-weight: 700;
			cursor: pointer;

			&:has(:checked) {
				background: var(--link);
				color: var(--page);
			}

			&.off:not(:has(:checked)) {
				color: var(--text-quiet);
				cursor: not-allowed;
			}

			&:has(:focus-visible) {
				outline: 3px solid var(--link);
				outline-offset: 3px;
			}

			& :global(svg) {
				inline-size: 1.15rem;
				block-size: 1.15rem;
			}
		}

		input {
			position: absolute;
			inset: 0;
			margin: 0;
			opacity: 0;
			cursor: inherit;
		}
	}

	@media (hover: hover) {
		fieldset label:hover:not(.off, :has(:checked)) {
			background: var(--link-tint);
		}
	}

	p,
	summary {
		font-size: 0.875rem;
	}

	summary {
		inline-size: fit-content;
		min-block-size: 24px;
		border-radius: 4px;
		color: var(--link);
		cursor: pointer;
	}
</style>
