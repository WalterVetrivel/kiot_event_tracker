<script lang="ts">
	import ArrowLeftRight from '@lucide/svelte/icons/arrow-left-right';
	import Check from '@lucide/svelte/icons/check';
	import ChevronLeft from '@lucide/svelte/icons/chevron-left';
	import ChevronRight from '@lucide/svelte/icons/chevron-right';
	import Download from '@lucide/svelte/icons/download';
	import MessageCircle from '@lucide/svelte/icons/message-circle';
	import Paperclip from '@lucide/svelte/icons/paperclip';
	import Pencil from '@lucide/svelte/icons/pencil';
	import Plus from '@lucide/svelte/icons/plus';
	import Send from '@lucide/svelte/icons/send';
	import SlidersHorizontal from '@lucide/svelte/icons/sliders-horizontal';
	import Undo2 from '@lucide/svelte/icons/undo-2';
	import Upload from '@lucide/svelte/icons/upload';
	import UserCheck from '@lucide/svelte/icons/user-check';
	import Users from '@lucide/svelte/icons/users';
	import Button from '#lib/components/Button.svelte';
	import Modal from '#lib/components/Modal.svelte';
	import Bin from '#lib/icons/Bin.svelte';
	import { toasts } from '#lib/toasts.svelte.ts';

	const colours = [
		['Page', '--page'],
		['Panel', '--panel'],
		['Header', '--header'],
		['Links and buttons', '--link'],
		['Main action', '--action'],
		['Missing files and errors', '--alert']
	];

	let modalOpen = $state(false);
	let progress = $state<'idle' | 'working' | 'done'>('idle');

	function save() {
		progress = 'working';
		setTimeout(() => (progress = 'done'), 1500);
		setTimeout(() => (progress = 'idle'), 2500);
	}
</script>

<svelte:head>
	<title>Style guide | KIOT Event Tracker</title>
</svelte:head>

<h1>Style guide</h1>
<p>The shared colours and controls. Hover over a button, or move to it with Tab, to see its icon move.</p>

<section>
	<h2>Colours</h2>
	<ul class="colours">
		{#each colours as [name, token] (token)}
			<li><span class="swatch" style:background="var({token})"></span>{name}</li>
		{/each}
	</ul>
</section>

<section>
	<h2>Buttons</h2>
	<div class="row">
		<Button icon={Plus} motion="turn" variant="main">Add event</Button>
		<Button icon={UserCheck} motion="grow" variant="main">Approve and allocate</Button>
		<Button icon={Check} motion="grow">Approve</Button>
		<Button icon={Undo2} motion="back">Send back</Button>
		<Button icon={Send} motion="forward">Send again to HOD</Button>
		<Button icon={Pencil} motion="tilt">Edit</Button>
		<Button icon={Users} motion="grow">Choose members</Button>
		<Button icon={Upload} motion="up">Add file</Button>
		<Button icon={Download} motion="down">Download</Button>
		<Button icon={SlidersHorizontal} motion="grow">Filters</Button>
		<Button icon={ArrowLeftRight} motion="forward">Switch person</Button>
		<Button icon={MessageCircle} motion="tilt">Open assistant</Button>
		<Button icon={Bin} motion="lid" variant="alert">Delete</Button>
	</div>
	<h3>Icon only, with a tooltip</h3>
	<div class="row">
		<Button icon={ChevronLeft} motion="back" label="Previous month" />
		<Button icon={ChevronRight} motion="forward" label="Next month" />
		<Button icon={Paperclip} motion="tilt" label="Attach a file" />
	</div>
	<h3>Working, done and disabled</h3>
	<div class="row">
		<Button icon={Check} motion="grow" variant="main" {progress} workingText="Saving" onclick={save}>
			{progress === 'done' ? 'Saved' : 'Save changes'}
		</Button>
		<Button icon={Send} disabled aria-describedby="why">Send message</Button>
		<span id="why">Type a message first.</span>
	</div>
</section>

<section>
	<h2>Modal and messages</h2>
	<p>The modal becomes a drawer from the bottom on phones.</p>
	<div class="row">
		<Button icon={Plus} motion="turn" onclick={() => (modalOpen = true)}>Open a modal</Button>
		<Button icon={Check} motion="grow" onclick={() => toasts.show('Event saved')}>
			Show a message
		</Button>
		<Button
			icon={Undo2}
			motion="back"
			onclick={() => toasts.show('The event could not be saved. Try again.', 'problem')}
		>
			Show a problem
		</Button>
	</div>
</section>

<Modal bind:open={modalOpen} title="Robotics Hands-on Workshop">
	<p>28 August 2026, Embedded Systems Lab. Hosted by ECE with Mech and SCINTEL.</p>
	{#snippet actions()}
		<Button icon={Pencil} motion="tilt" onclick={() => (modalOpen = false)}>Edit</Button>
		<Button
			icon={Check}
			motion="grow"
			variant="main"
			onclick={() => {
				toasts.show('Event approved');
				modalOpen = false;
			}}
		>
			Approve
		</Button>
	{/snippet}
</Modal>

<style>
	h1 + p,
	h2 + p {
		margin-block-start: 0.5rem;
		color: var(--text-quiet);
	}

	section {
		margin-block-start: 2.5rem;
	}

	h3 {
		margin-block-start: 1.5rem;
		font-size: 1rem;
	}

	.row,
	.colours {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.75rem;
		margin-block-start: 1rem;
	}

	.colours {
		gap: 1rem 1.5rem;
		padding: 0;
		list-style: none;

		li {
			display: flex;
			align-items: center;
			gap: 0.5rem;
		}
	}

	.swatch {
		inline-size: 2.5rem;
		block-size: 2.5rem;
		border: 1px solid var(--control-line);
		border-radius: 8px;
	}
</style>
