<script lang="ts">
	import FileText from '@lucide/svelte/icons/file-text';
	import { page } from '$app/state';
	import type { Report, ReportSource } from '#lib/api.ts';
	import { dateRange } from '#lib/dates.ts';
	import { withQuery } from '#lib/links.ts';
	import { FILE_TYPES, list, lowerFirst } from '#lib/wording.ts';

	type Result = NonNullable<Report['result']>;
	let { rows, labelledby }: { rows: Result['rows']; labelledby: string } = $props();

	const hasPeople = $derived(rows.some((row) => row.people.length));
	const hasMissing = $derived(page.data.report?.conditions.missing);

	/** Each file once. A quote belongs to the row, and the others show where a name was found. */
	function sources(row: Result['rows'][number]): ReportSource[] {
		const all = row.source?.quote ? [row.source] : row.people.flatMap((each) => each.source ?? []);
		const found = all.length || !row.source ? all : [row.source];
		return found.filter(
			(source, i) =>
				found.findIndex(
					(other) => other.document_id === source.document_id && other.page === source.page
				) === i
		);
	}
</script>

<!-- A wide table scrolls by keyboard too. -->
<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div class="wrapper" role="region" aria-labelledby={labelledby} tabindex="0">
	<table>
		<thead>
			<tr>
				<th scope="col">Event</th>
				<th scope="col">Date</th>
				<th scope="col">Departments</th>
				{#if hasPeople}<th scope="col">Resource persons</th>{/if}
				{#if hasMissing}<th scope="col">Missing</th>{/if}
				<th scope="col">Source</th>
			</tr>
		</thead>
		<tbody>
			{#each rows as row (row.event_id)}
				<tr>
					<th scope="row">
						<a
							class="event-link"
							href={withQuery(page.url, { event: row.event_id })}
							data-sveltekit-reset="false">{row.title}</a
						>
					</th>
					<td data-label="Date">{dateRange(row.start_date, row.end_date)}</td>
					<td data-label="Departments">{row.departments.join(', ')}</td>
					{#if hasPeople}
						<td data-label="Resource persons">
							{#each row.people as person, i (i)}
								<p>
									<strong>{person.name}</strong>
									{[person.designation, person.organisation].filter(Boolean).join(', ')}
								</p>
							{/each}
						</td>
					{/if}
					{#if hasMissing}
						<td data-label="Missing">
							{list(
								row.missing.map((type, i) => {
									const name = FILE_TYPES[type as keyof typeof FILE_TYPES];
									return i ? lowerFirst(name) : name;
								})
							)}
						</td>
					{/if}
					<td data-label="Source">
						{#each sources(row) as source (`${source.document_id}-${source.page}`)}
							{#if source.quote}<q>{source.quote}</q>{/if}
							<a
								class="file"
								href="/api/documents/{source.document_id}/file#page={source.page}"
								target="_blank"
								rel="noopener"
							>
								<FileText />
								<span>
									{source.document}, page {source.page}
									<span class="visually-hidden">(new tab)</span>
								</span>
							</a>
						{:else}
							<span class="hint">Event details</span>
						{/each}
					</td>
				</tr>
			{/each}
		</tbody>
	</table>
</div>

<style>
	.wrapper {
		container-type: inline-size;
		border: 1px solid var(--line);
		border-radius: 12px;
		overflow-x: auto;
	}

	table {
		inline-size: 100%;
		border-collapse: collapse;
		text-align: start;
	}

	th,
	td {
		padding: 0.75rem 1rem;
		text-align: start;
		vertical-align: top;
		overflow-wrap: anywhere;
	}

	thead th {
		background: var(--link-tint);
		font-family: var(--heading-font);
		font-size: 0.875rem;
		font-weight: 600;
		overflow-wrap: normal;
	}

	tbody tr {
		position: relative;
		border-block-start: 1px solid var(--line);

		@media (hover: hover) {
			&:hover {
				background: var(--link-tint);
			}
		}
	}

	td:first-of-type {
		white-space: nowrap;
	}

	/* The whole row opens the event. File links stay on top. */
	.event-link::after {
		content: '';
		position: absolute;
		inset: 0;
	}

	.file {
		position: relative;
		z-index: 1;
		display: inline-flex;
		gap: 0.35rem;
		min-block-size: 24px;

		& :global(svg) {
			flex: none;
			inline-size: 1.1rem;
			block-size: 1.4rem;
		}
	}

	q {
		display: block;
		margin-block-end: 0.35rem;
	}

	td strong {
		display: block;
	}

	p + p {
		margin-block-start: 0.5rem;
	}

	/* Each row becomes a card, with its headings inside. */
	@container (width < 640px) {
		table,
		tbody,
		tr,
		tbody th,
		td {
			display: block;
		}

		thead {
			display: none;
		}

		tr {
			padding-block: 0.75rem;
		}

		tbody tr:first-child {
			border-block-start: 0;
		}

		th,
		td {
			padding-block: 0.2rem;
		}

		tbody th {
			font-size: 1.0625rem;
		}

		td::before {
			content: attr(data-label) ': ';
			color: var(--text-quiet);
			font-size: 0.9375rem;
		}

		td :is(p, strong) {
			display: inline;
		}

		td p + p::before {
			content: '; ';
		}
	}
</style>
