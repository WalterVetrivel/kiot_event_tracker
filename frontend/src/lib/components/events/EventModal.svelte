<script lang="ts">
	import LoaderCircle from '@lucide/svelte/icons/loader-circle';
	import PencilLine from '@lucide/svelte/icons/pencil-line';
	import { untrack } from 'svelte';
	import { goto, invalidate } from '$app/navigation';
	import { page } from '$app/state';
	import { api, messageOf, type DocumentInfo, type EventDetails, type FileType, type Me } from '#lib/api.ts';
	import { withQuery } from '#lib/links.ts';
	import type { Lists } from '#lib/lists.ts';
	import { toasts } from '#lib/toasts.svelte.ts';
	import Button from '../Button.svelte';
	import Modal from '../Modal.svelte';
	import ConfirmStep from './ConfirmStep.svelte';
	import EventForm from './EventForm.svelte';
	import EventSummary, { type Step } from './EventSummary.svelte';
	import PeopleForm from './PeopleForm.svelte';
	import ReturnForm from './ReturnForm.svelte';
	import TeamForm from './TeamForm.svelte';
	import TextCheck from './TextCheck.svelte';
	import UploadForm from './UploadForm.svelte';

	interface Props {
		event: EventDetails | null;
		problem: string | null;
		me: Me;
		lists: Lists;
	}

	let { event, problem, me, lists }: Props = $props();

	let step = $state<Step | 'details' | 'return' | 'upload' | 'remove' | 'text'>('details');
	let fileType = $state<FileType>('circular');
	let document = $state.raw<DocumentInfo>();
	/** A new profile is read first, because its details can fill in the form. */
	let waitForProfile = $state(false);
	let restoring = $state(false);

	// Keeps the last event on show while the modal closes.
	let shown = $state.raw<EventDetails | null>(null);
	let open = $state(false);
	$effect.pre(() => {
		if (event) {
			const another = untrack(() => event.id !== shown?.id || !open);
			if (another) {
				step = untrack(() => page.state.step) ?? 'details';
				document = undefined;
				waitForProfile = false;
			}
			shown = event;
		}
		open = event !== null || problem !== null;
	});

	// Follows the background reading of new files until it is finished.
	const isReading = (d: DocumentInfo) => d.index_status === 'queued' || d.index_status === 'reading';
	const reading = $derived(event?.documents.some(isReading));
	const readingProfile = $derived(
		// The event may not list the new file yet.
		waitForProfile && !event?.documents.some((d) => d.id === document?.id && !isReading(d))
	);
	$effect(() => {
		if (!(step === 'details' ? reading : step === 'people' && readingProfile)) return;
		const timer = setInterval(() => invalidate('app:events').catch(() => {}), 2000);
		return () => clearInterval(timer);
	});

	const titles = {
		details: '',
		edit: 'Edit event',
		team: 'Choose the team',
		review: 'Review event',
		return: 'Send back',
		delete: 'Delete event',
		people: 'Resource persons',
		upload: 'Add file',
		remove: 'Remove file',
		text: 'Text of the file'
	};
	const withdrawing = $derived(shown?.created_by.id === me.id && shown?.state !== 'approved');
	const title = $derived.by(() => {
		if (!shown || problem) return 'Event not found';
		if (step === 'delete' && withdrawing) return 'Withdraw event';
		return titles[step] || shown.title;
	});

	const back = () => (step = 'details');

	const close = () =>
		goto(withQuery(page.url, { event: null }), { replace: true, reset: false });

	async function saved(message: string) {
		toasts.show(message);
		await invalidate('app:events');
		back();
	}

	async function restore() {
		restoring = true;
		try {
			await api(`/events/${shown!.id}/restore`, { method: 'POST' });
			await saved('Event restored.');
		} catch (error) {
			toasts.show(messageOf(error), 'problem');
		} finally {
			restoring = false;
		}
	}
</script>

<Modal
	bind:open={
		() => open,
		(value) => {
			open = value;
			if (!value && page.url.searchParams.has('event')) close();
		}
	}
	{title}
	wide={step === 'details' && shown?.state === 'approved' && !problem}
	closeOnOutsideClick={step === 'details'}
>
	{#if problem}
		<p>{problem}</p>
	{:else if shown}
		{#key shown.id}
			{#if step === 'details'}
				<EventSummary
					event={shown}
					{me}
					{restoring}
					onstep={(next) => (step = next)}
					onrestore={restore}
					onadd={(type) => {
						fileType = type;
						step = 'upload';
					}}
					onremove={(chosen) => {
						document = chosen;
						step = 'remove';
					}}
					ontext={(chosen) => {
						document = chosen;
						step = 'text';
					}}
				/>
			{:else if step === 'edit'}
				<EventForm event={shown} {me} {lists} onsaved={saved} oncancel={back} />
			{:else if step === 'team' || step === 'review'}
				<TeamForm
					event={shown}
					review={step === 'review'}
					onsaved={saved}
					oncancel={back}
					onreturn={() => (step = 'return')}
					onconflict={async () => {
						await invalidate('app:events');
						back();
					}}
				/>
			{:else if step === 'return'}
				<ReturnForm event={shown} onsaved={saved} oncancel={() => (step = 'review')} />
			{:else if step === 'delete'}
				<ConfirmStep
					question={withdrawing
						? `Withdraw “${shown.title}”? Your HOD will no longer see it as waiting.`
						: `Delete “${shown.title}”? You can restore it for 30 days.`}
					action={withdrawing ? 'Withdraw' : 'Delete'}
					workingText={withdrawing ? 'Withdrawing' : 'Deleting'}
					run={() => api(`/events/${shown!.id}?version=${shown!.version}`, { method: 'DELETE' })}
					ondone={async () => {
						toasts.show(withdrawing ? 'Event withdrawn.' : 'Event deleted.');
						await close();
						await invalidate('app:events');
					}}
					oncancel={back}
				/>
			{:else if step === 'upload'}
				<UploadForm
					event={shown}
					type={fileType}
					oncancel={back}
					onsaved={async (message, added) => {
						await saved(message);
						if (added.type === 'profile') {
							document = added;
							waitForProfile = true;
							step = 'people';
						}
					}}
				/>
			{:else if step === 'people' && readingProfile}
				<div class="form">
					<p class="reading" role="status">
						<LoaderCircle /> Reading the profile, to fill in the details for you to check
					</p>
					<div class="form-actions">
						<Button icon={PencilLine} motion="tilt" onclick={() => (waitForProfile = false)}>
							Fill them in myself
						</Button>
					</div>
				</div>
			{:else if step === 'people'}
				<PeopleForm
					event={shown}
					profileId={document?.type === 'profile' ? document.id : undefined}
					oncancel={() => {
						document = undefined;
						waitForProfile = false;
						back();
					}}
					onsaved={(message) => {
						document = undefined;
						waitForProfile = false;
						saved(message);
					}}
				/>
			{:else if step === 'remove' && document}
				<ConfirmStep
					question="Remove “{document.name}” from this event? The file is deleted and cannot be restored."
					action="Remove file"
					workingText="Removing"
					run={() => api(`/documents/${document!.id}`, { method: 'DELETE' })}
					ondone={() => {
						document = undefined;
						saved('File removed.');
					}}
					oncancel={() => {
						document = undefined;
						back();
					}}
				/>
			{:else if step === 'text' && document}
				<TextCheck
					{document}
					onback={() => {
						document = undefined;
						back();
					}}
					onsaved={() => invalidate('app:events')}
				/>
			{/if}
		{/key}
	{/if}
</Modal>

<style>
	.reading {
		display: flex;
		align-items: center;
		gap: 0.6rem;

		& :global(svg) {
			flex: none;
			color: var(--link);
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		.reading :global(svg) {
			animation: spin 1s linear infinite;
		}
	}

	@keyframes spin {
		to {
			rotate: 1turn;
		}
	}
</style>
