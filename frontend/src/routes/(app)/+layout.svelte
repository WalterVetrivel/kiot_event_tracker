<script lang="ts">
	import { goto, invalidate } from '$app/navigation';
	import { page } from '$app/state';
	import { adding } from '#lib/adding.svelte.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import Modal from '#lib/components/Modal.svelte';
	import EventForm from '#lib/components/events/EventForm.svelte';
	import { withQuery } from '#lib/links.ts';
	import { toasts } from '#lib/toasts.svelte.ts';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();
</script>

{@render children()}

<Modal bind:open={adding.open} title={adding.prepared ? 'Check the new event' : 'Add event'} closeOnOutsideClick={false}>
	{#if adding.open}
		<EventForm
			me={data.me}
			lists={data.lists}
			day={adding.day}
			prepared={adding.prepared}
			oncancel={() => (adding.open = false)}
			onsaved={async (message, event) => {
				adding.open = false;
				toasts.show(message);
				await (adding.prepared ? assistant.decided() : invalidate('app:events'));
				// An HOD's event is approved at once, so choosing its team is the next step.
				if (event.state === 'approved') {
					await goto(withQuery(page.url, { event: event.id }), { reset: false });
				}
			}}
		/>
	{/if}
</Modal>
