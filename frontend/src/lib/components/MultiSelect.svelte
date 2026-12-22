<script lang="ts" module>
	export interface Option {
		id: number;
		name: string;
		hint?: string;
		group?: string;
	}
</script>

<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import ChevronDown from '@lucide/svelte/icons/chevron-down';
	import X from '@lucide/svelte/icons/x';
	import { Dropdown } from '#lib/dropdown.svelte.ts';
	import Field from './Field.svelte';

	interface Props {
		label: string;
		/** Options of one group must follow each other. */
		options: Option[];
		chosen: number[];
		/** Cannot be removed, such as the host department. */
		locked?: number;
		lockedText?: string;
		placeholder?: string;
		hint?: string;
		optional?: boolean;
		error?: string;
	}

	let {
		label,
		options,
		chosen = $bindable(),
		locked,
		lockedText,
		placeholder,
		hint,
		optional,
		error
	}: Props = $props();

	const id = $props.id();
	let words = $state('');
	let input: HTMLInputElement;

	const picked = $derived(options.filter((option) => chosen.includes(option.id)));
	const found = $derived.by(() => {
		const wanted = words.toLowerCase().split(/\s+/).filter(Boolean);
		return options.filter((option) => {
			const text = `${option.name} ${option.hint ?? ''} ${option.group ?? ''}`.toLowerCase();
			return wanted.every((word) => text.includes(word));
		});
	});
	const groups = $derived.by(() => {
		const result: { name?: string; items: { option: Option; index: number }[] }[] = [];
		found.forEach((option, index) => {
			if (!result.length || result.at(-1)!.name !== option.group) {
				result.push({ name: option.group, items: [] });
			}
			result.at(-1)!.items.push({ option, index });
		});
		return result;
	});

	const list = new Dropdown(
		() => found.length,
		(index) => toggle(found[index])
	);

	function toggle(option: Option) {
		if (option.id === locked) return;
		chosen = chosen.includes(option.id)
			? chosen.filter((each) => each !== option.id)
			: [...chosen, option.id];
		if (words) {
			// The whole list comes back, so the place in the shorter one no longer counts.
			words = '';
			list.active = -1;
		}
	}

	function remove(option: Option) {
		toggle(option);
		input.focus();
	}

	function keydown(event: KeyboardEvent) {
		if (event.key === 'Backspace' && !words) {
			const last = picked.findLast((option) => option.id !== locked);
			if (last) toggle(last);
			return;
		}
		// Enter never sends the form from here.
		if (event.key === 'Enter') event.preventDefault();
		list.keydown(event);
	}
</script>

<Field {label} {hint} {optional} {error}>
	{#snippet control(props)}
		<!-- The input inside is what the keyboard uses. Clicking the box around it only helps the mouse. -->
		<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
		<div
			class={['box', { wrong: error }]}
			style:anchor-name="--{id}"
			onmousedown={(event) => {
				if (event.target !== input) event.preventDefault();
			}}
			onclick={(event) => {
				if ((event.target as Element).closest('button')) return;
				// Clicking the arrow or the empty part of the box again closes the list.
				if (list.open && event.target !== input) return list.close();
				input.focus();
				list.show();
			}}
		>
			{#each picked as option (option.id)}
				<span class="chip">
					{option.name}
					{#if option.id === locked}
						{#if lockedText}<span class="hint">{lockedText}</span>{/if}
					{:else}
						<button type="button" aria-label="Remove {option.name}" onclick={() => remove(option)}>
							<X />
						</button>
					{/if}
				</span>
			{/each}
			<input
				{...props}
				bind:this={input}
				role="combobox"
				type="text"
				autocomplete="off"
				autocapitalize="none"
				spellcheck="false"
				placeholder={picked.length ? undefined : placeholder}
				aria-autocomplete="list"
				aria-expanded={list.open && found.length > 0}
				aria-controls={list.open && found.length ? `${id}-list` : undefined}
				aria-activedescendant={list.open && list.active >= 0
					? `${id}-${found[list.active]?.id}`
					: undefined}
				bind:value={words}
				oninput={() => list.show(words.trim() && found.length ? 0 : -1)}
				onkeydown={keydown}
				onblur={() => {
					list.close();
					words = '';
				}}
			/>
			<span class="arrow" aria-hidden="true"><ChevronDown /></span>
		</div>
		<!-- Keeping the mouse press from moving focus keeps the list open. -->
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div
			class="dropdown"
			popover="manual"
			style:position-anchor="--{id}"
			onmousedown={(event) => event.preventDefault()}
			{@attach list.attach}
		>
			{#if list.open}
				{#if found.length}
					<div role="listbox" id="{id}-list" aria-label={label} aria-multiselectable="true">
						{#each groups as group, i (group.name ?? '')}
							<div
								role={group.name ? 'group' : 'presentation'}
								aria-labelledby={group.name ? `${id}-group-${i}` : undefined}
							>
								{#if group.name}
									<div class="group" id="{id}-group-{i}" role="presentation">{group.name}</div>
								{/if}
								{#each group.items as { option, index } (option.id)}
									<!-- The keyboard reaches options through the input. -->
									<!-- svelte-ignore a11y_click_events_have_key_events, a11y_interactive_supports_focus -->
									<div
										role="option"
										id="{id}-{option.id}"
										class="option"
										aria-selected={chosen.includes(option.id)}
										aria-disabled={option.id === locked || undefined}
										data-active={index === list.active}
										onclick={() => toggle(option)}
									>
										<span class="tick">{#if chosen.includes(option.id)}<Check />{/if}</span>
										<span>
											{option.name}
											{#if option.hint}<span class="hint">{option.hint}</span>{/if}
										</span>
									</div>
								{/each}
							</div>
						{/each}
					</div>
				{:else}
					<p class="none" role="status">Nothing matches “{words.trim()}”.</p>
				{/if}
			{/if}
		</div>
	{/snippet}
</Field>

<style>
	.box {
		position: relative;
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.35rem;
		min-block-size: 44px;
		padding: 0.3rem 2.5rem 0.3rem 0.4rem;
		border: 1px solid var(--control-line);
		border-radius: 8px;
		background: var(--panel);
		cursor: text;

		&:has(input:focus-visible) {
			outline: 3px solid var(--link);
			outline-offset: 3px;
		}

		&.wrong {
			border: 2px solid var(--alert);
		}
	}

	input {
		flex: 1 1 7rem;
		min-inline-size: 0;
		min-block-size: 32px;
		padding: 0 0.35rem;
		border: 0;
		background: none;
		color: var(--text);
		outline: none;

		&::placeholder {
			color: var(--text-quiet);
			opacity: 1;
		}
	}

	.chip {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		min-block-size: 32px;
		padding-inline: 0.65rem;
		border-radius: 8px;
		background: var(--link-tint);
		color: var(--link);
		font-weight: 700;
		line-height: 1.2;

		.hint {
			font-weight: 400;
		}
	}

	button {
		display: grid;
		place-items: center;
		inline-size: 28px;
		block-size: 28px;
		margin-inline-end: -0.5rem;
		padding: 0;
		border: 0;
		border-radius: 6px;
		background: none;
		color: inherit;
		cursor: pointer;

		&:focus-visible {
			outline-offset: 0;
		}

		& :global(svg) {
			inline-size: 1rem;
			block-size: 1rem;
		}
	}

	.arrow {
		position: absolute;
		inset-block: 0;
		inset-inline-end: 0.75rem;
		display: grid;
		place-items: center;
		pointer-events: none;

		& :global(svg) {
			inline-size: 1.15rem;
			block-size: 1.15rem;
		}
	}

	.group {
		padding: 0.6rem 0.75rem 0.2rem;
		color: var(--text-quiet);
		font-size: 0.875rem;
		font-weight: 700;
	}

	.tick {
		flex: none;
		inline-size: 1.15rem;
		color: var(--link);

		& :global(svg) {
			display: block;
			inline-size: 1.15rem;
			block-size: 1.15rem;
		}
	}

	.option {
		&[aria-selected='true'] {
			font-weight: 700;
		}

		&[aria-disabled] {
			cursor: default;
		}

		.hint {
			font-weight: 400;
		}
	}

	.none {
		padding: 0.75rem;
	}

	@media (hover: hover) {
		button:hover {
			background: var(--link);
			color: var(--page);
		}
	}
</style>
