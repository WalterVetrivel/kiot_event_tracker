<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import UserPlus from '@lucide/svelte/icons/user-plus';
	import X from '@lucide/svelte/icons/x';
	import { tick, untrack } from 'svelte';
	import { api, type EventDetails, type ResourcePerson } from '#lib/api.ts';
	import Bin from '#lib/icons/Bin.svelte';
	import { Submission, focusFirstProblem } from '#lib/submission.svelte.ts';
	import { PERSON_TYPES } from '#lib/wording.ts';
	import Button from '../Button.svelte';
	import Field from '../Field.svelte';

	interface Props {
		event: EventDetails;
		/** The profile that was just added, so new people are linked to it. */
		profileId?: number;
		onsaved: (message: string) => void;
		oncancel: () => void;
	}

	let { event, profileId, onsaved, oncancel }: Props = $props();

	interface Row {
		key: number;
		name: string;
		designation: string;
		organisation: string;
		type: ResourcePerson['type'] | '';
		document_id: number | null;
	}

	const profiles = $derived(event.documents.filter((document) => document.type === 'profile'));
	let nextKey = 0;
	const blank = (): Row => ({
		key: nextKey++,
		name: '',
		designation: '',
		organisation: '',
		type: '',
		document_id: profileId ?? (profiles.length === 1 ? profiles[0].id : null)
	});

	let rows = $state<Row[]>(
		untrack(() => {
			const known = event.resource_persons.map((person) => ({
				key: nextKey++,
				name: person.name,
				designation: person.designation ?? '',
				organisation: person.organisation ?? '',
				type: person.type,
				document_id: person.document_id
			}));
			// A new profile usually means a new person, who may already be filled in from it.
			const filled = known.some((row) => !profileId || row.document_id === profileId);
			return filled ? known : [...known, blank()];
		})
	);
	const unconfirmed = $derived(event.resource_persons.some((person) => !person.confirmed));

	const sending = new Submission();
	let form: HTMLFormElement;
	let mistakes = $state<Record<string, string>>({});
	const errors = $derived({ ...sending.fields, ...mistakes });

	async function add() {
		rows.push(blank());
		await tick();
		form.querySelector<HTMLElement>('fieldset:last-of-type input')?.focus();
	}

	async function remove(index: number) {
		rows.splice(index, 1);
		mistakes = {};
		sending.fields = {};
		await tick();
		form.querySelector<HTMLElement>('.add button')?.focus();
	}

	async function save(submit: SubmitEvent) {
		submit.preventDefault();
		mistakes = {};
		rows.forEach((row, i) => {
			if (row.name.trim().length < 2) mistakes[`people.${i}.name`] = 'Enter the person’s name.';
			if (!row.type) mistakes[`people.${i}.type`] = 'Choose one.';
		});
		if (Object.keys(mistakes).length) return focusFirstProblem(form);
		const people = rows.map(({ name, designation, organisation, type, document_id }) => ({
			name,
			designation: designation.trim() || null,
			organisation: organisation.trim() || null,
			type,
			document_id
		}));
		const worked = await sending.run(() =>
			api(`/events/${event.id}/resource-persons`, { method: 'PUT', body: { people } })
		);
		if (worked) onsaved('Resource persons saved.');
		else focusFirstProblem(form);
	}
</script>

<form class="form" bind:this={form} onsubmit={save} novalidate>
	<p class="hint">
		{unconfirmed
			? 'Check these details against the profile. They count in reports once you save them.'
			: 'These details are used in reports, such as a list of industry speakers.'}
	</p>
	{#if sending.problem}<p class="problem" role="alert">{sending.problem}</p>{/if}
	{#each rows as row, i (row.key)}
		<fieldset>
			<legend>Person {i + 1}</legend>
			<div class="pair">
				<Field label="Name" error={errors[`people.${i}.name`]}>
					{#snippet control(props)}
						<input
							{...props}
							class="input"
							maxlength="200"
							autocomplete="off"
							required
							bind:value={row.name}
							oninput={() => delete mistakes[`people.${i}.name`]}
						/>
					{/snippet}
				</Field>
				<Field label="Type" error={errors[`people.${i}.type`]}>
					{#snippet control(props)}
						<select
							{...props}
							class="input"
							required
							bind:value={row.type}
							onchange={() => delete mistakes[`people.${i}.type`]}
						>
							<option value="" disabled>Choose</option>
							{#each Object.entries(PERSON_TYPES) as [value, label] (value)}
								<option {value}>{label}</option>
							{/each}
						</select>
					{/snippet}
				</Field>
				<Field label="Designation" optional error={errors[`people.${i}.designation`]}>
					{#snippet control(props)}
						<input {...props} class="input" maxlength="200" autocomplete="off" bind:value={row.designation} />
					{/snippet}
				</Field>
				<Field label="Organisation" optional error={errors[`people.${i}.organisation`]}>
					{#snippet control(props)}
						<input {...props} class="input" maxlength="200" autocomplete="off" bind:value={row.organisation} />
					{/snippet}
				</Field>
			</div>
			{#if profiles.length}
				<Field label="Profile" optional error={errors[`people.${i}.document_id`]}>
					{#snippet control(props)}
						<select {...props} class="input" bind:value={row.document_id}>
							<option value={null}>None</option>
							{#each profiles as profile (profile.id)}
								<option value={profile.id}>{profile.name}</option>
							{/each}
						</select>
					{/snippet}
				</Field>
			{/if}
			<div class="remove">
				<Button icon={Bin} motion="lid" variant="quiet" onclick={() => remove(i)}>
					Remove person {i + 1}
				</Button>
			</div>
		</fieldset>
	{/each}
	<div class="add">
		<Button icon={UserPlus} motion="grow" onclick={add}>Add a person</Button>
	</div>
	<div class="form-actions">
		<Button icon={X} motion="turn" variant="quiet" onclick={oncancel}>
			{profileId ? 'Do this later' : 'Cancel'}
		</Button>
		<Button
			type="submit"
			variant="main"
			icon={Check}
			motion="grow"
			progress={sending.working ? 'working' : 'idle'}
			workingText="Saving"
		>
			Confirm details
		</Button>
	</div>
</form>

<style>
	fieldset {
		display: grid;
		gap: 1rem;
		min-inline-size: 0;
		margin: 0;
		padding: 1rem;
		border: 1px solid var(--line);
		border-radius: 10px;
	}

	legend {
		padding-inline: 0.35rem;
		font-family: var(--heading-font);
		font-weight: 600;
	}
</style>
