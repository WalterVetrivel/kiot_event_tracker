<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import ArrowLeft from '@lucide/svelte/icons/arrow-left';
	import ExternalLink from '@lucide/svelte/icons/external-link';
	import { onMount } from 'svelte';
	import { api, messageOf, type DocumentInfo, type DocumentPage, type DocumentText } from '#lib/api.ts';
	import Button from '../Button.svelte';
	import Field from '../Field.svelte';

	interface Props {
		document: DocumentInfo;
		onsaved: () => void;
		onback: () => void;
	}

	let { document, onsaved, onback }: Props = $props();

	let text = $state<DocumentText>();
	let problem = $state('');
	let typed = $state<Record<number, string>>({});
	let progress = $state<Record<number, 'idle' | 'working' | 'done'>>({});

	onMount(async () => {
		try {
			text = await api<DocumentText>(`/documents/${document.id}/text`);
			typed = Object.fromEntries(text.pages.map((page) => [page.page, page.text]));
		} catch (error) {
			problem = messageOf(error);
		}
	});

	function note(page: DocumentPage): string {
		if (page.unclear) return 'This page was hard to read. Compare it with the file and correct it.';
		if (page.source === 'ocr') return 'Read from a scan.';
		return page.source === 'corrected' ? 'Corrected by a person.' : '';
	}

	async function save(page: DocumentPage) {
		if (!text) return;
		problem = '';
		progress[page.page] = 'working';
		try {
			const body = { page: page.page, text: typed[page.page] };
			const saved = await api<DocumentPage>(`/documents/${document.id}/text`, {
				method: 'PATCH',
				body
			});
			text.pages = text.pages.map((other) => (other.page === saved.page ? saved : other));
			typed[page.page] = saved.text;
			progress[page.page] = 'done';
			onsaved();
			setTimeout(() => (progress[page.page] = 'idle'), 1000);
		} catch (error) {
			problem = messageOf(error);
			progress[page.page] = 'idle';
		}
	}
</script>

<div class="form">
	<p>
		This is the text that was read from
		<a href="/api/documents/{document.id}/file" target="_blank" rel="noopener">
			{document.name}<ExternalLink aria-hidden="true" /><span class="visually-hidden">
				(opens in a new tab)</span
			></a
		>. Search and answers use it.
	</p>
	{#if problem}<p class="problem" role="alert">{problem}</p>{/if}
	{#if text && !text.pages.length}<p>No text has been read from this file.</p>{/if}
	{#each text?.pages ?? [] as page (page.page)}
		{const label = $derived(text!.pages.length > 1 ? `Page ${page.page}` : 'Text')}
		{#if text?.can_correct}
			<div class="page">
				<Field {label} hint={note(page)}>
					{#snippet control(props)}
						<textarea {...props} class="input" bind:value={typed[page.page]}></textarea>
					{/snippet}
				</Field>
				{#if typed[page.page] !== page.text || page.unclear || (progress[page.page] ?? 'idle') !== 'idle'}
					<Button
						icon={Check}
						motion="grow"
						progress={progress[page.page] ?? 'idle'}
						workingText="Saving"
						onclick={() => save(page)}
					>
						{progress[page.page] === 'done'
							? 'Saved'
							: typed[page.page] === page.text
								? 'The text is right'
								: 'Save text'}
					</Button>
				{/if}
			</div>
		{:else}
			<section>
				<h2>{label}</h2>
				<p class="hint">{note(page)}</p>
				<p class="read">{page.text || 'No text was found.'}</p>
			</section>
		{/if}
	{/each}
	<div class="form-actions">
		<Button icon={ArrowLeft} motion="back" onclick={onback}>Back to the event</Button>
	</div>
</div>

<style>
	a :global(svg) {
		inline-size: 1em;
		block-size: 1em;
		margin-inline-start: 0.25em;
		vertical-align: -0.125em;
	}

	.page {
		display: grid;
		gap: 0.75rem;
		justify-items: start;

		& > :global(.field) {
			inline-size: 100%;
		}
	}

	h2 {
		font-size: 1rem;
	}

	.read {
		margin-block-start: 0.5rem;
		overflow-wrap: anywhere;
		white-space: pre-wrap;
	}
</style>
