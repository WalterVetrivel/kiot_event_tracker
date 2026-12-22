<script lang="ts">
	import Plus from '@lucide/svelte/icons/plus';
	import { invalidate } from '$app/navigation';
	import { api, type Choice } from '#lib/api.ts';
	import { Submission } from '#lib/submission.svelte.ts';
	import Button from '../Button.svelte';

	interface Props {
		label: string;
		/** What one choice is called, such as "club". */
		one: string;
		path: '/departments' | '/clubs';
		choices: Choice[];
		chosen: number[];
		/** Cannot be unticked, such as the host department. */
		locked?: number;
		error?: string;
	}

	let { label, one, path, choices, chosen = $bindable(), locked, error }: Props = $props();

	const id = $props.id();
	const adding = new Submission();
	let name = $state('');
	let status = $state('');

	async function add() {
		const wanted = name.trim();
		if (!wanted) return;
		status = '';
		await adding.run(async () => {
			const entry = await api<Choice>(path, { method: 'POST', body: { name: wanted } });
			const known = choices.some((choice) => choice.id === entry.id);
			if (!known) await invalidate('app:lists');
			if (!chosen.includes(entry.id)) chosen = [...chosen, entry.id];
			status = known ? `${entry.name} is in the list and is now selected.` : `${entry.name} added.`;
			name = '';
		});
	}
</script>

<fieldset aria-describedby={error ? `${id}-error` : undefined} data-invalid={error ? true : undefined}>
	<legend>{label}</legend>
	<div class="choices">
		{#each choices as choice (choice.id)}
			<label>
				<input
					type="checkbox"
					value={choice.id}
					bind:group={chosen}
					disabled={choice.id === locked}
				/>
				{choice.name}{#if choice.id === locked}<span class="hint">&nbsp;(host)</span>{/if}
			</label>
		{/each}
	</div>
	{#if error}<p class="problem" id="{id}-error">{error}</p>{/if}
	<div class="new">
		<label for="{id}-new" class="visually-hidden">New {one}</label>
		<input
			id="{id}-new"
			class="input"
			placeholder="New {one}"
			maxlength="80"
			autocomplete="off"
			bind:value={name}
			onkeydown={(event) => {
				if (event.key !== 'Enter') return;
				event.preventDefault();
				add();
			}}
		/>
		<Button
			icon={Plus}
			motion="turn"
			progress={adding.working ? 'working' : 'idle'}
			workingText="Adding"
			onclick={add}
		>
			Add to list
		</Button>
	</div>
	<p role="status" class={adding.problem ? 'problem' : 'hint'}>
		{adding.fields.name ?? adding.problem ?? ''}{adding.problem ? '' : status}
	</p>
</fieldset>

<style>
	fieldset {
		min-inline-size: 0;
		margin: 0;
		padding: 0;
		border: 0;
	}

	legend {
		margin-block-end: 0.5rem;
		padding: 0;
		font-weight: 700;
	}

	.choices {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;

		label {
			display: flex;
			align-items: center;
			gap: 0.5rem;
			min-block-size: 44px;
			padding: 0.25rem 0.85rem;
			border: 1px solid var(--control-line);
			border-radius: 10px;
			cursor: pointer;

			&:has(:checked) {
				border-color: var(--link);
				background: var(--link-tint);
				font-weight: 700;
			}

			&:has(:disabled) {
				cursor: default;
			}

			&:has(:focus-visible) {
				outline: 3px solid var(--link);
				outline-offset: 3px;
			}
		}

		input {
			inline-size: 1.1rem;
			block-size: 1.1rem;
			outline: none;
		}
	}

	.problem {
		margin-block-start: 0.5rem;
	}

	.new {
		display: flex;
		gap: 0.5rem;
		margin-block-start: 0.75rem;

		.input {
			flex: 1 1 8rem;
			min-inline-size: 0;
		}
	}
</style>
