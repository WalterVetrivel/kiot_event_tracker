<script lang="ts">
	import X from '@lucide/svelte/icons/x';
	import Bin from '#lib/icons/Bin.svelte';
	import { Submission } from '#lib/submission.svelte.ts';
	import Button from '../Button.svelte';

	interface Props {
		question: string;
		action: string;
		workingText: string;
		run: () => Promise<unknown>;
		ondone: () => void;
		oncancel: () => void;
	}

	let { question, action, workingText, run, ondone, oncancel }: Props = $props();

	const sending = new Submission();
</script>

<div class="form">
	<p>{question}</p>
	{#if sending.problem}<p class="problem" role="alert">{sending.problem}</p>{/if}
	<div class="form-actions">
		<Button icon={X} motion="turn" variant="quiet" onclick={oncancel}>Cancel</Button>
		<Button
			icon={Bin}
			motion="lid"
			variant="alert"
			progress={sending.working ? 'working' : 'idle'}
			{workingText}
			onclick={async () => {
				if (await sending.run(run)) ondone();
			}}
		>
			{action}
		</Button>
	</div>
</div>
