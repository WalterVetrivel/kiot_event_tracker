<script lang="ts">
	import CircleAlert from '@lucide/svelte/icons/circle-alert';
	import FileText from '@lucide/svelte/icons/file-text';
	import LoaderCircle from '@lucide/svelte/icons/loader-circle';
	import PencilLine from '@lucide/svelte/icons/pencil-line';
	import Plus from '@lucide/svelte/icons/plus';
	import { goto } from '$app/navigation';
	import type { ReportSummary } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import Button from '#lib/components/Button.svelte';
	import Modal from '#lib/components/Modal.svelte';
	import ReportForm from '#lib/components/reports/ReportForm.svelte';
	import { moment } from '#lib/dates.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let adding = $state(false);

	const STATES = {
		draft: { icon: PencilLine, text: () => 'Not run yet' },
		running: { icon: LoaderCircle, text: () => 'Checking files' },
		ready: {
			icon: FileText,
			text: ({ found }: ReportSummary) => `${found} ${found === 1 ? 'event' : 'events'} found`
		},
		failed: { icon: CircleAlert, text: () => 'Did not finish' }
	};
</script>

<svelte:head>
	<title>Reports | KIOT Event Tracker</title>
</svelte:head>

<div class="top">
	<h1>Reports</h1>
	<Button icon={Plus} motion="turn" onclick={() => (adding = true)}>New report</Button>
</div>

{#if data.reports.length}
	<ul>
		{#each data.reports as report (report.id)}
			{const { icon: Icon, text } = $derived(STATES[report.status])}
			<li class={report.status}>
				<Icon />
				<div>
					<h2><a href="/reports/{report.id}">{report.question}</a></h2>
					<p class="hint">
						<strong>{text(report)}</strong>
						<span>{moment(report.finished_at ?? report.created_at)}</span>
					</p>
				</div>
			</li>
		{/each}
	</ul>
{:else}
	<div class="empty">
		<p>
			A report finds every event that meets your conditions, shows where each fact came from, and
			lists the events it could not check. You can save it as a Word or Excel file.
		</p>
		<p>Choose the conditions yourself, or ask the assistant in your own words.</p>
		<Button
			icon={FileText}
			motion="grow"
			onclick={() => {
				assistant.draft = 'Which events last semester had industry resource persons?';
				assistant.show();
			}}
		>
			Try an example with the assistant
		</Button>
	</div>
{/if}

<Modal bind:open={adding} title="New report" closeOnOutsideClick={false}>
	{#if adding}
		<ReportForm
			lists={data.lists}
			oncancel={() => (adding = false)}
			onstarted={(report) => {
				adding = false;
				goto(`/reports/${report.id}`);
			}}
		/>
	{/if}
</Modal>

<style>
	.top {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		margin-block-end: 1.5rem;
	}

	ul {
		display: grid;
		gap: 0.75rem;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		position: relative;
		display: flex;
		align-items: center;
		gap: 1rem;
		padding: 1rem 1.25rem;
		border: 1px solid var(--line);
		border-radius: 12px;
		background: var(--panel);

		& > :global(svg) {
			flex: none;
			color: var(--link);
		}

		&.failed > :global(svg) {
			color: var(--alert);
		}

		&:has(a:focus-visible) {
			outline: 3px solid var(--link);
			outline-offset: 3px;
		}

		@media (hover: hover) {
			&:hover {
				border-color: var(--link);
				background: var(--link-tint);
			}
		}
	}

	h2 {
		font-size: 1.0625rem;
		overflow-wrap: anywhere;
	}

	h2 a {
		color: var(--text);
		text-decoration: none;
		outline: none;

		&::after {
			content: '';
			position: absolute;
			inset: 0;
		}
	}

	.hint {
		display: flex;
		flex-wrap: wrap;
		gap: 0 1rem;
	}

	.empty {
		display: grid;
		gap: 1rem;
		justify-items: start;
		max-inline-size: 38rem;
	}

	@media (prefers-reduced-motion: no-preference) {
		.running > :global(svg) {
			animation: spin 1s linear infinite;
		}
	}

	@keyframes spin {
		to {
			rotate: 1turn;
		}
	}
</style>
