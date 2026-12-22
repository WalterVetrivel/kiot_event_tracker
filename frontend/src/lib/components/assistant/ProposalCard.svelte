<script lang="ts" module>
	import CalendarPlus from '@lucide/svelte/icons/calendar-plus';
	import CircleCheck from '@lucide/svelte/icons/circle-check';
	import CircleX from '@lucide/svelte/icons/circle-x';
	import ClockAlert from '@lucide/svelte/icons/clock-alert';
	import FileUp from '@lucide/svelte/icons/file-up';
	import Pencil from '@lucide/svelte/icons/pencil';
	import ShieldCheck from '@lucide/svelte/icons/shield-check';
	import Users from '@lucide/svelte/icons/users';
	import Bin from '#lib/icons/Bin.svelte';

	const ICONS = {
		create_event: CalendarPlus,
		update_event: Pencil,
		delete_event: Bin,
		review_event: ShieldCheck,
		assign_team: Users,
		upload_document: FileUp
	};

	const ENDED = {
		approved: { icon: CircleCheck, text: 'Approved' },
		rejected: { icon: CircleX, text: 'Rejected. Nothing changed.' },
		expired: { icon: ClockAlert, text: 'Too old to approve. Nothing changed.' }
	};
</script>

<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import X from '@lucide/svelte/icons/x';
	import { page } from '$app/state';
	import { adding } from '#lib/adding.svelte.ts';
	import { api, type EventDetails, type Proposal } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import { withQuery } from '#lib/links.ts';
	import { Submission } from '#lib/submission.svelte.ts';
	import Button from '../Button.svelte';

	let { proposal }: { proposal: Proposal } = $props();

	const id = $props.id();
	const Icon = $derived(ICONS[proposal.tool]);
	const deciding = new Submission();
	let doing = $state<'approve' | 'reject'>();

	async function decide(what: 'approve' | 'reject') {
		doing = what;
		const worked = await deciding.run(() =>
			api<EventDetails | null>(`/proposals/${proposal.id}/${what}`, { method: 'POST' })
		);
		doing = undefined;
		if (!worked) return;
		assistant.said = what === 'approve' ? 'Approved.' : 'Rejected.';
		await assistant.decided();
	}

	/** The old card is closed, so only the new one can be approved. */
	async function prepareAgain() {
		await decide('reject');
		const values = proposal.changes.map(({ field, after }) => `${field}: ${after ?? 'not set'}`);
		await assistant.ask(
			['The event has changed. Prepare this again.', proposal.summary, ...values].join('\n')
		);
	}
</script>

<div class={['card', proposal.state]} role="group" aria-labelledby={id}>
	<h3 {id}><Icon /> <span>{proposal.summary}</span></h3>
	{#if proposal.changes.length}
		<dl>
			{#each proposal.changes as { field, before, after } (field)}
				<div>
					<dt>{field}</dt>
					<dd>
						{#if before}<del><span class="visually-hidden">Was </span>{before}</del>{/if}
						<ins><span class="visually-hidden">Will be </span>{after ?? 'Not set'}</ins>
					</dd>
				</div>
			{/each}
		</dl>
	{/if}
	{#if proposal.state === 'waiting'}
		{#if deciding.problem}
			<p class="problem" role="alert">{deciding.problem}</p>
		{/if}
		<div class="actions">
			<Button
				icon={X}
				motion="turn"
				variant="quiet"
				progress={doing === 'reject' ? 'working' : 'idle'}
				workingText="Rejecting"
				onclick={() => decide('reject')}
			>
				Reject
			</Button>
			{#if deciding.conflict}
				<Button
					icon={RefreshCw}
					motion="turn"
					variant="main"
					onclick={prepareAgain}
				>
					Prepare again
				</Button>
			{:else}
				{#if proposal.tool === 'create_event'}
					<Button icon={Pencil} motion="tilt" onclick={() => adding.show('', proposal)}>
						Edit first
					</Button>
				{/if}
				<Button
					icon={Check}
					motion="grow"
					variant={proposal.tool === 'delete_event' ? 'alert' : 'main'}
					progress={doing === 'approve' ? 'working' : 'idle'}
					workingText="Approving"
					onclick={() => decide('approve')}
				>
					Approve
				</Button>
			{/if}
		</div>
	{:else}
		{const ended = $derived(ENDED[proposal.state])}
		{const Mark = $derived(ended.icon)}
		<p class="ended">
			<Mark />
			{ended.text}
			{#if proposal.state === 'approved' && proposal.event_id && proposal.tool !== 'delete_event'}
				<a
					href={withQuery(page.url, { event: proposal.event_id })}
					data-sveltekit-reset="false"
					onclick={() => !assistant.wide && assistant.show(false)}>Open event</a
				>
			{/if}
		</p>
	{/if}
</div>

<style>
	.card {
		display: grid;
		gap: 0.75rem;
		padding: 0.9rem;
		border: 2px solid var(--action);
		border-radius: 12px;
		background: var(--panel);

		&:not(.waiting) {
			border: 1px solid var(--line);
		}
	}

	h3 {
		display: flex;
		gap: 0.5rem;
		font-size: 1rem;
		overflow-wrap: anywhere;

		& :global(svg) {
			flex: none;
			inline-size: 1.25rem;
			block-size: 1.25rem;
			color: var(--link);
		}
	}

	dl {
		display: grid;
		gap: 0.5rem;
		margin: 0;
		font-size: 0.9375rem;
	}

	dl div {
		display: grid;
		grid-template-columns: 6.5rem 1fr;
		gap: 0.5rem;
	}

	dt {
		color: var(--text-quiet);
	}

	dd {
		min-inline-size: 0;
		margin: 0;
		overflow-wrap: anywhere;
	}

	del,
	ins {
		display: block;
	}

	del {
		color: var(--text-quiet);
	}

	ins {
		font-weight: 700;
		text-decoration: none;
	}

	.actions {
		display: flex;
		flex-wrap: wrap;
		justify-content: flex-end;
		gap: 0.5rem;
	}

	.ended {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.4rem;
		color: var(--text-quiet);
		font-weight: 700;

		& :global(svg) {
			inline-size: 1.2rem;
			block-size: 1.2rem;
		}
	}

	.approved .ended :global(svg) {
		color: var(--link);
	}
</style>
