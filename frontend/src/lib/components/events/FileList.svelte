<script lang="ts">
	import CircleCheck from '@lucide/svelte/icons/circle-check';
	import Clock from '@lucide/svelte/icons/clock';
	import FileText from '@lucide/svelte/icons/file-text';
	import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
	import Upload from '@lucide/svelte/icons/upload';
	import type { DocumentInfo, EventDetails, FileType } from '#lib/api.ts';
	import { moment } from '#lib/dates.ts';
	import Bin from '#lib/icons/Bin.svelte';
	import { FILE_TYPES, fileSize, readingState } from '#lib/wording.ts';
	import Button from '../Button.svelte';

	interface Props {
		event: EventDetails;
		onadd: (type: FileType) => void;
		onremove: (document: DocumentInfo) => void;
		ontext: (document: DocumentInfo) => void;
	}

	let { event, onadd, onremove, ontext }: Props = $props();

	const types = Object.keys(FILE_TYPES) as FileType[];
	const canChange = $derived(event.can.includes('files'));

	const state = (type: FileType) => (type === 'other' ? 'not_needed' : event.files[type]);

	function status(type: FileType): string {
		switch (state(type)) {
			case 'missing':
				return 'Missing';
			case 'not_due':
				return type === 'circular' ? 'Needed by the start date' : 'Needed after the event';
			case 'not_needed':
				return type === 'other' ? 'Optional' : 'Not needed for this category';
		}
		return 'Added';
	}
</script>

<ul class="types">
	{#each types as type (type)}
		{const documents = $derived(event.documents.filter((document) => document.type === type))}
		<li data-state={state(type)}>
			<div class="head">
				<div>
					<h3>{FILE_TYPES[type]}</h3>
					{#if !documents.length || type !== 'other'}
						<p class="status">
							{#if state(type) === 'added'}<CircleCheck />
							{:else if state(type) === 'missing'}<TriangleAlert />
							{:else if state(type) === 'not_due'}<Clock />{/if}
							{status(type)}
						</p>
					{/if}
				</div>
				{#if canChange}
					<Button icon={Upload} motion="up" onclick={() => onadd(type)}>
						Add<span class="visually-hidden">&nbsp;file: {FILE_TYPES[type]}</span>
					</Button>
				{/if}
			</div>
			{#each documents as document (document.id)}
				<div class="document">
					<div>
						<a href="/api/documents/{document.id}/file" target="_blank" rel="noopener">
							{document.name}<span class="visually-hidden">&nbsp;(opens in a new tab)</span>
						</a>
						<p class="hint">
							{fileSize(document.size_bytes)}, added by {document.uploaded_by.name},
							{moment(document.uploaded_at)}
							{#if document.participant_count !== null}
								<br />{document.participant_count} participants
							{/if}
						</p>
						<p class={document.index_status === 'failed' ? 'problem' : 'hint'}>
							{#if document.index_status === 'check_text'}
								<strong class="problem">Check text.</strong> Parts of this scan were hard to read.
							{:else}
								{readingState(document)}
							{/if}
						</p>
					</div>
					<div class="tools">
						{#if document.index_status === 'ready' || document.index_status === 'check_text'}
							<Button
								icon={FileText}
								motion="grow"
								variant="quiet"
								label="See the text of {document.name}"
								onclick={() => ontext(document)}
							/>
						{/if}
						{#if canChange}
							<Button
								icon={Bin}
								motion="lid"
								variant="quiet"
								label="Remove {document.name}"
								onclick={() => onremove(document)}
							/>
						{/if}
					</div>
				</div>
			{/each}
		</li>
	{/each}
</ul>

<style>
	.types {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		padding-block: 0.75rem;
		border-block-start: 1px solid var(--line);
	}

	.head,
	.document {
		display: flex;
		align-items: start;
		justify-content: space-between;
		gap: 0.75rem;
	}

	.document {
		margin-block-start: 0.5rem;

		& > :first-child {
			min-inline-size: 0;
		}
	}

	h3 {
		font-size: 1rem;
	}

	a {
		font-weight: 700;
		overflow-wrap: anywhere;
	}

	.status {
		display: flex;
		align-items: center;
		gap: 0.35rem;
		color: var(--text-quiet);
		font-size: 0.9375rem;

		[data-state='missing'] & {
			color: var(--alert);
			font-weight: 700;
		}

		& :global(svg) {
			flex: none;
			inline-size: 1rem;
			block-size: 1rem;
		}
	}

	.tools {
		display: flex;
		flex: none;
	}
</style>
