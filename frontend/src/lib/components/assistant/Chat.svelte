<script lang="ts">
	import Cloud from '@lucide/svelte/icons/cloud';
	import FileText from '@lucide/svelte/icons/file-text';
	import Laptop from '@lucide/svelte/icons/laptop';
	import LoaderCircle from '@lucide/svelte/icons/loader-circle';
	import Paperclip from '@lucide/svelte/icons/paperclip';
	import Send from '@lucide/svelte/icons/send';
	import Square from '@lucide/svelte/icons/square';
	import X from '@lucide/svelte/icons/x';
	import { tick } from 'svelte';
	import type { ChatMessage, Me } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import Bin from '#lib/icons/Bin.svelte';
	import Button from '../Button.svelte';
	import Answer from './Answer.svelte';
	import ModelSwitch from './ModelSwitch.svelte';
	import ProposalCard from './ProposalCard.svelte';

	interface Props {
		me: Me;
		titleId: string;
		onclose: () => void;
	}

	let { me, titleId, onclose }: Props = $props();

	const id = $props.id();
	let list = $state<HTMLElement>();
	let form: HTMLFormElement;
	let box: HTMLTextAreaElement;
	let picker: HTMLInputElement;
	let clearing = $state(false);

	const IDEAS = $derived([
		'Which events last semester had industry resource persons?',
		me.is_hod ? 'Which events are waiting for my approval?' : 'Which events am I the in-charge of?',
		'Which completed events have files missing?'
	]);

	const empty = $derived(
		assistant.loaded && !assistant.messages.length && !assistant.waiting.length && !assistant.answer
	);
	const canUse = $derived(assistant.status?.[assistant.status.mode].ready ?? false);

	// The newest message stays in view, unless the person has scrolled up to read.
	let follow = true;
	$effect(() => {
		void [assistant.messages, assistant.waiting, assistant.answer?.text, assistant.answer?.status];
		if (list && follow) list.scrollTop = list.scrollHeight;
	});

	async function ask(question = assistant.draft) {
		follow = true;
		const asked = assistant.ask(question);
		await tick();
		box.focus();
		await asked;
	}
</script>

{#snippet question(text: string, files: string[] = [])}
	<div class="question">
		<span class="visually-hidden">You asked:</span>
		<p>{text}</p>
		{#each files as name, i (i)}<p class="file"><Paperclip /> {name}</p>{/each}
	</div>
{/snippet}

{#snippet message(each: ChatMessage)}
	{#if each.role === 'user'}
		{@render question(each.text)}
	{:else}
		<div class="reply">
			<span class="visually-hidden">The assistant answered:</span>
			<Answer text={each.text} citations={each.citations} />
			{#each each.proposals as proposal (proposal.id)}<ProposalCard {proposal} />{/each}
			{#each each.reports as report (report.id)}
				<a
					class="report"
					href="/reports/{report.id}"
					onclick={() => !assistant.wide && assistant.show(false)}
				>
					<FileText />
					<span><strong>{report.question}</strong> Open the report</span>
				</a>
			{/each}
			{#if each.model}
				<p class="model">
					{#if each.local}<Laptop />{:else}<Cloud />{/if}
					{each.model.slice(each.model.indexOf('/') + 1)}
				</p>
			{/if}
		</div>
	{/if}
{/snippet}

<div class="chat">
	<div class="top">
		<!-- The drawer moves focus here when it opens. -->
		<h2 id={titleId} tabindex="-1">Assistant</h2>
		{#if assistant.messages.length && !assistant.answer}
			<Button
				icon={Bin}
				motion="lid"
				variant="quiet"
				label="Clear chat"
				onclick={() => (clearing = true)}
			/>
		{/if}
		<Button icon={X} motion="turn" variant="quiet" label="Close assistant" onclick={onclose} />
	</div>
	{#if clearing}
		<div class="clearing" role="group" aria-label="Clear chat">
			<p>Clear the whole chat? Events and saved reports stay.</p>
			<div class="buttons">
				<Button icon={X} motion="turn" variant="quiet" onclick={() => (clearing = false)}>
					Keep
				</Button>
				<Button
					icon={Bin}
					motion="lid"
					variant="alert"
					onclick={async () => {
						await assistant.clear();
						clearing = false;
						box.focus();
					}}
				>
					Clear chat
				</Button>
			</div>
		</div>
	{:else if assistant.status}
		<div class="switch"><ModelSwitch status={assistant.status} /></div>
	{/if}

	<!-- Scrolls by keyboard too, so it can be reached with Tab. -->
	<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
	<div
		bind:this={list}
		class="messages"
		role="region"
		aria-label="Chat"
		tabindex="0"
		onscroll={({ currentTarget: at }) =>
			(follow = at.scrollHeight - at.scrollTop - at.clientHeight < 60)}
	>
		{#if empty}
			<div class="ideas">
				<p>
					Ask about events and what is inside their files. The assistant can also prepare changes,
					and nothing changes until you approve.
				</p>
				{#each IDEAS as idea (idea)}
					<button type="button" disabled={!canUse} onclick={() => ask(idea)}>{idea}</button>
				{/each}
			</div>
		{/if}
		{#each assistant.messages as each (each.id)}{@render message(each)}{/each}
		{#each assistant.waiting as proposal (proposal.id)}<ProposalCard {proposal} />{/each}
		{#if assistant.answer}
			{@render question(assistant.answer.question, assistant.answer.files)}
			<div class="reply">
				{#if assistant.answer.text}<Answer text={assistant.answer.text} />{/if}
				<p class="working"><LoaderCircle /> {assistant.answer.status}</p>
			</div>
		{/if}
	</div>
	<p class="visually-hidden" role="status">{assistant.answer?.status ?? assistant.said}</p>

	<form
		bind:this={form}
		onsubmit={(submit) => {
			submit.preventDefault();
			ask();
		}}
	>
		{#if assistant.problem}
			<div class="trouble" role="alert">
				<p class="problem">{assistant.problem}</p>
				{#if assistant.limited && assistant.status?.ollama.ready}
					<Button
						icon={Laptop}
						motion="grow"
						onclick={async () => {
							const { local_model, ollama } = assistant.status!;
							await assistant.use('ollama', local_model ?? ollama.models[0]);
							await ask();
						}}
					>
						Answer with Ollama
					</Button>
				{/if}
			</div>
		{/if}
		{#if assistant.files.length}
			<ul class="files">
				{#each assistant.files as file (file.staged_file_id)}
					<li>
						<Paperclip /> <span>{file.name}</span>
						<Button
							icon={X}
							motion="turn"
							variant="quiet"
							label="Remove {file.name}"
							onclick={() =>
								(assistant.files = assistant.files.filter((each) => each !== file))}
						/>
					</li>
				{/each}
			</ul>
		{/if}
		<label class="visually-hidden" for="{id}-box">Ask about events</label>
		<textarea
			bind:this={box}
			id="{id}-box"
			class="input"
			rows="1"
			maxlength="4000"
			placeholder="Ask about events"
			bind:value={assistant.draft}
			onkeydown={(event) => {
				if (event.key !== 'Enter' || event.shiftKey) return;
				event.preventDefault();
				// Enter also confirms a word in Tamil and other input methods. Safari only shows
				// that through the old key code.
				if (event.isComposing || event.keyCode === 229) return;
				form.requestSubmit();
			}}
		></textarea>
		<div class="buttons">
			<input
				bind:this={picker}
				type="file"
				hidden
				multiple
				accept=".pdf,.docx,.xlsx,.pptx,.jpg,.jpeg,.png"
				onchange={async () => {
					await assistant.attach([...picker.files!]);
					picker.value = '';
				}}
			/>
			<Button
				icon={Paperclip}
				motion="tilt"
				variant="quiet"
				label="Attach a file"
				disabled={!canUse}
				progress={assistant.attaching ? 'working' : 'idle'}
				onclick={() => picker.click()}
			/>
			{#if assistant.answer}
				<Button icon={Square} motion="grow" onclick={() => assistant.stop()}>Stop</Button>
			{:else}
				<Button type="submit" icon={Send} motion="forward" variant="main" disabled={!canUse}>
					Ask
				</Button>
			{/if}
		</div>
	</form>
</div>

<style>
	.chat {
		display: flex;
		flex-direction: column;
		block-size: 100%;
		min-block-size: 0;
	}

	.top {
		display: flex;
		align-items: center;
		padding: 0.5rem 0.5rem 0.25rem 1rem;

		h2 {
			flex: 1;
			font-size: 1.125rem;
			outline: none;
		}
	}

	.switch,
	.clearing {
		padding: 0 1rem 0.75rem;
		border-block-end: 1px solid var(--line);
	}

	.clearing {
		display: grid;
		gap: 0.5rem;
	}

	.messages {
		display: flex;
		flex: 1;
		flex-direction: column;
		gap: 1rem;
		min-block-size: 0;
		padding: 1rem;
		overflow-y: auto;
		overscroll-behavior: contain;

		&:focus-visible {
			outline-offset: -3px;
		}
	}

	.ideas {
		display: grid;
		gap: 0.6rem;

		p {
			margin-block-end: 0.4rem;
		}

		button {
			min-block-size: 44px;
			padding: 0.6rem 0.9rem;
			border: 1px solid var(--line);
			border-radius: 12px;
			background: var(--panel);
			color: var(--link);
			font-weight: 700;
			line-height: 1.35;
			text-align: start;
			cursor: pointer;

			&:disabled {
				color: var(--text-quiet);
				cursor: not-allowed;
			}

			@media (hover: hover) {
				&:hover:enabled {
					border-color: var(--link);
					background: var(--link-tint);
				}
			}
		}
	}

	.question {
		align-self: flex-end;
		max-inline-size: 88%;
		padding: 0.6rem 0.9rem;
		border-radius: 14px;
		border-end-end-radius: 4px;
		background: var(--link-tint);
		overflow-wrap: anywhere;
		white-space: pre-line;
	}

	.reply {
		display: grid;
		gap: 0.75rem;
	}

	.file,
	.model,
	.working {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		color: var(--text-quiet);
		font-size: 0.875rem;

		& :global(svg) {
			flex: none;
			inline-size: 1rem;
			block-size: 1rem;
		}
	}

	.working {
		font-size: 1rem;
	}

	.report {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.9rem;
		border: 1px solid var(--line);
		border-radius: 12px;
		background: var(--panel);
		text-decoration: none;

		strong {
			display: block;
			color: var(--text);
		}

		& :global(svg) {
			flex: none;
		}

		@media (hover: hover) {
			&:hover {
				border-color: var(--link);
				background: var(--link-tint);
			}
		}
	}

	form {
		display: grid;
		gap: 0.6rem;
		padding: 0.75rem 1rem max(0.75rem, env(safe-area-inset-bottom));
		border-block-start: 1px solid var(--line);
	}

	textarea.input {
		min-block-size: 44px;
		max-block-size: 9rem;
		resize: none;
	}

	.buttons {
		display: flex;
		justify-content: space-between;
		gap: 0.5rem;
	}

	.clearing .buttons {
		justify-content: flex-end;
	}

	.trouble {
		display: grid;
		gap: 0.5rem;
		justify-items: start;
	}

	.files {
		display: grid;
		margin: 0;
		padding: 0;
		list-style: none;

		li {
			display: flex;
			align-items: center;
			gap: 0.4rem;
		}

		span {
			flex: 1;
			overflow-wrap: anywhere;
		}

		& > li > :global(svg) {
			flex: none;
			inline-size: 1rem;
			block-size: 1rem;
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		.working :global(svg) {
			animation: spin 1s linear infinite;
		}
	}

	@keyframes spin {
		to {
			rotate: 1turn;
		}
	}
</style>
