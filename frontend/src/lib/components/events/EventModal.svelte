<script lang="ts">
	import { untrack } from 'svelte';
	import { goto, invalidate } from '$app/navigation';
	import { page } from '$app/state';
	import { api, messageOf, type DocumentInfo, type EventDetails, type FileType, type Me } from '#lib/api.ts';
	import { withQuery } from '#lib/links.ts';
	import type { Lists } from '#lib/lists.ts';
	import { toasts } from '#lib/toasts.svelte.ts';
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
	let restoring = $state(false);

	// Keeps the last event on show while the modal closes.
	let shown = $state.raw<EventDetails | null>(null);
	let open = $state(false);
	$effect.pre(() => {
		if (event) {
			const another = untrack(() => event.id !== shown?.id || !open);
			if (another) step = untrack(() => page.state.step) ?? 'details';
			shown = event;
		}
		open = event !== null || problem !== null;
	});

	// Follows the background reading of new files until it is finished.
	const reading = $derived(
		event?.documents.some((d) => d.index_status === 'queued' || d.index_status === 'reading')
	);
	$effect(() => {
		if (!reading || step !== 'details') return;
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
							step = 'people';
						}
					}}
				/>
			{:else if step === 'people'}
				<PeopleForm
					event={shown}
					profileId={document?.type === 'profile' ? document.id : undefined}
					oncancel={() => {
						document = undefined;
						back();
					}}
					onsaved={(message) => {
						document = undefined;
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
