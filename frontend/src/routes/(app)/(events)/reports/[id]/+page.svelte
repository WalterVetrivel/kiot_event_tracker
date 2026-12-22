<script lang="ts">
	import ArrowLeft from '@lucide/svelte/icons/arrow-left';
	import FileSpreadsheet from '@lucide/svelte/icons/file-spreadsheet';
	import FileText from '@lucide/svelte/icons/file-text';
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import SlidersHorizontal from '@lucide/svelte/icons/sliders-horizontal';
	import { goto, invalidate } from '$app/navigation';
	import { page } from '$app/state';
	import { api, messageOf } from '#lib/api.ts';
	import Button from '#lib/components/Button.svelte';
	import Modal from '#lib/components/Modal.svelte';
	import ConfirmStep from '#lib/components/events/ConfirmStep.svelte';
	import ReportForm from '#lib/components/reports/ReportForm.svelte';
	import ReportTable from '#lib/components/reports/ReportTable.svelte';
	import { dateRange, moment } from '#lib/dates.ts';
	import Bin from '#lib/icons/Bin.svelte';
	import { withQuery } from '#lib/links.ts';
	import { toasts } from '#lib/toasts.svelte.ts';
	import { WHY_NOT } from '#lib/wording.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const id = $props.id();
	const report = $derived(data.report);
	const result = $derived(report.result);
	const running = $derived(report.status === 'running');
	let step = $state<'conditions' | 'delete'>();
	let starting = $state(false);

	// Asks again after each answer, so slow answers never pile up.
	$effect(() => {
		if (!running) return;
		void data.report;
		const timer = setTimeout(() => invalidate('app:reports'), 1500);
		return () => clearTimeout(timer);
	});

	async function run() {
		starting = true;
		try {
			await api(`/reports/${report.id}/run`, { method: 'POST' });
			await invalidate('app:reports');
		} catch (error) {
			toasts.show(messageOf(error), 'problem');
		} finally {
			starting = false;
		}
	}
</script>

<svelte:head>
	<title>{report.question} | KIOT Event Tracker</title>
</svelte:head>

<a class="back" href="/reports"><ArrowLeft /> Reports</a>
<h1>{report.question}</h1>
<ul class="conditions" aria-label="Conditions">
	{#each report.in_words as words (words)}<li>{words}</li>{:else}<li>All approved events</li>{/each}
</ul>
<div class="buttons">
	{#if report.status === 'ready'}
		<a class="save" href="/api/reports/{report.id}/file?format=docx" download>
			<FileText /> Save as Word
		</a>
		<a class="save" href="/api/reports/{report.id}/file?format=xlsx" download>
			<FileSpreadsheet /> Save as Excel
		</a>
	{/if}
	{#if !running}
		<Button icon={SlidersHorizontal} motion="tilt" variant="quiet" onclick={() => (step = 'conditions')}>
			Change conditions
		</Button>
		<Button
			icon={RefreshCw}
			motion="turn"
			variant={report.status === 'draft' ? 'main' : 'quiet'}
			progress={starting ? 'working' : 'idle'}
			workingText="Starting"
			onclick={run}
		>
			{report.status === 'draft' ? 'Run report' : 'Run again'}
		</Button>
	{/if}
	<Button icon={Bin} motion="lid" variant="quiet" label="Delete report" onclick={() => (step = 'delete')} />
</div>

{#if running}
	<div class="progress">
		<label for="{id}-progress">
			{result?.total ? `Checked ${result.checked} of ${result.total} events` : 'Finding the events'}
		</label>
		<progress id="{id}-progress" max={result?.total || 1} value={result?.total ? result.checked : undefined}
		></progress>
		<p class="hint">You can leave this page. The report carries on.</p>
	</div>
{:else if report.status === 'draft'}
	<p>This report has not been run yet.</p>
{:else if report.status === 'failed'}
	<p class="problem" role="alert">{result?.error ?? 'The report did not finish. Run it again.'}</p>
{/if}

<p class="visually-hidden" role="status">
	{running ? 'Checking events' : report.status === 'ready' ? 'The report is ready.' : ''}
</p>

{#if result && (report.status === 'ready' || result.rows.length)}
	<section>
		<h2 id="{id}-found">
			{result.rows.length}
			{result.rows.length === 1 ? 'event' : 'events'} found
		</h2>
		{#if report.finished_at}<p class="hint">Made on {moment(report.finished_at)}</p>{/if}
		{#if result.rows.length}
			<ReportTable rows={result.rows} labelledby="{id}-found" />
		{:else}
			<p>No event meets all of these conditions.</p>
		{/if}
	</section>
	{#if result.not_checked.length}
		<section>
			<h2>Could not be checked <span>{result.not_checked.length}</span></h2>
			<p class="hint">These events might also belong in this report.</p>
			<ul class="unchecked">
				{#each result.not_checked as event (event.event_id)}
					<li>
						<a
							href={withQuery(page.url, { event: event.event_id })}
							data-sveltekit-reset="false">{event.title}</a
						>
						<span class="hint">{dateRange(event.start_date, event.start_date)}</span>
						<span class="reason">{WHY_NOT[event.reason]}</span>
					</li>
				{/each}
			</ul>
		</section>
	{/if}
{/if}

<Modal
	title={step === 'delete' ? 'Delete this report?' : 'Change conditions'}
	closeOnOutsideClick={false}
	bind:open={() => !!step, (open) => open || (step = undefined)}
>
	{#if step === 'conditions'}
		<ReportForm
			{report}
			lists={data.lists}
			oncancel={() => (step = undefined)}
			onstarted={() => {
				step = undefined;
				invalidate('app:reports');
			}}
		/>
	{:else if step === 'delete'}
		<ConfirmStep
			question="The events and files in it are not affected."
			action="Delete report"
			workingText="Deleting"
			run={() => api(`/reports/${report.id}`, { method: 'DELETE' })}
			oncancel={() => (step = undefined)}
			ondone={() => {
				step = undefined;
				toasts.show('Report deleted.');
				goto('/reports');
			}}
		/>
	{/if}
</Modal>

<style>
	.back {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		min-block-size: 44px;
		font-weight: 700;

		& :global(svg) {
			inline-size: 1.15rem;
			block-size: 1.15rem;
		}
	}

	h1 {
		overflow-wrap: anywhere;
	}

	.conditions {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
		margin: 1rem 0 0;
		padding: 0;
		list-style: none;

		li {
			padding: 0.2rem 0.75rem;
			border-radius: 99px;
			background: var(--link-tint);
			color: var(--link);
			font-weight: 700;
		}
	}

	.buttons {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-block: 1rem 1.5rem;
	}

	/* Links, because they give a file, but they look like the other buttons. */
	.save {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		min-block-size: 44px;
		padding: 0.5rem 1rem;
		border: 1px solid var(--link);
		border-radius: 10px;
		font-weight: 700;
		line-height: 1.2;
		text-decoration: none;

		& :global(svg) {
			inline-size: 1.25em;
			block-size: 1.25em;
		}

		@media (hover: hover) {
			&:hover {
				background: var(--link-tint);
			}
		}

		@media (prefers-reduced-motion: no-preference) {
			& :global(svg) {
				transition: translate 220ms ease-out;
			}

			&:is(:hover, :focus-visible) :global(svg) {
				translate: 0 3px;
			}
		}
	}

	.progress {
		display: grid;
		gap: 0.4rem;
		max-inline-size: 32rem;

		label {
			font-weight: 700;
		}

		progress {
			inline-size: 100%;
		}
	}

	section {
		margin-block-start: 2rem;

		h2 {
			font-size: 1.25rem;

			span {
				color: var(--text-quiet);
			}
		}

		.hint {
			margin-block-end: 0.75rem;
		}
	}

	.unchecked {
		display: grid;
		margin: 0;
		padding: 0;
		list-style: none;

		li {
			position: relative;
			display: grid;
			grid-template-columns: minmax(0, 1fr) auto;
			gap: 0 1rem;
			padding: 0.75rem 0.5rem;
			border-block-start: 1px solid var(--line);

			@media (hover: hover) {
				&:hover {
					background: var(--link-tint);
				}
			}
		}

		a {
			font-weight: 700;

			&::after {
				content: '';
				position: absolute;
				inset: 0;
			}
		}

		.hint {
			margin: 0;
		}

		.reason {
			grid-column: 1 / -1;
			color: var(--text-quiet);
		}
	}
</style>
