<script lang="ts">
	import LogIn from '@lucide/svelte/icons/log-in';
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import { goto, invalidateAll } from '$app/navigation';
	import { page } from '$app/state';
	import { ApiError, api, safeNext, type Me } from '#lib/api.ts';
	import Button from '#lib/components/Button.svelte';
	import { toasts } from '#lib/toasts.svelte.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let choosing = $state<number | null>(null);

	async function choose(id: number) {
		if (choosing !== null) return;
		choosing = id;
		try {
			await api<Me>('/auth/login', { method: 'POST', body: { user_id: id } });
			const next = safeNext(page.url.searchParams.get('next'), page.url.origin);
			await goto(next, { invalidateAll: true });
		} catch (error) {
			toasts.show(error instanceof ApiError ? error.message : 'Sign-in failed. Try again.', 'problem');
		} finally {
			choosing = null;
		}
	}
</script>

<svelte:head>
	<title>Sign in | KIOT Event Tracker</title>
</svelte:head>

<h1>Choose who to sign in as</h1>
<p>This is a demo with sample people, so there are no passwords.</p>

{#if data.listProblem}
	<p role="alert">{data.listProblem}</p>
	<div class="retry">
		<Button icon={RefreshCw} motion="turn" onclick={() => invalidateAll()}>Try again</Button>
	</div>
{/if}

<div class="departments">
	{#each data.departments as department (department.id)}
		<section aria-labelledby="department-{department.id}">
			<h2 id="department-{department.id}">
				{department.code}
				<span>{department.name}</span>
			</h2>
			<ul>
				{#each department.people as person (person.id)}
					<li>
						<button type="button" onclick={() => choose(person.id)} aria-busy={choosing === person.id}>
							<span class="name">{person.name}</span>
							{#if person.is_hod}<span class="hod">HOD</span>{/if}
							<LogIn />
						</button>
					</li>
				{/each}
			</ul>
		</section>
	{/each}
</div>

<style>
	h1 + p {
		margin-block-start: 0.5rem;
		color: var(--text-quiet);
	}

	[role='alert'] {
		margin-block-start: 1.5rem;
		color: var(--alert);
		font-weight: 700;
	}

	.retry {
		margin-block-start: 1rem;
	}

	.departments {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(min(19rem, 100%), 1fr));
		gap: 2rem 1.5rem;
		margin-block-start: 2rem;
	}

	h2 {
		font-size: 1.25rem;

		span {
			display: block;
			margin-block-start: 0.15rem;
			color: var(--text-quiet);
			font-size: 0.9375rem;
			font-weight: 400;
		}
	}

	ul {
		margin: 0.75rem 0 0;
		padding: 0;
		border-block-start: 1px solid var(--line);
		list-style: none;
	}

	li {
		border-block-end: 1px solid var(--line);
	}

	button {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		inline-size: 100%;
		min-block-size: 48px;
		padding: 0.5rem 0.75rem;
		border: 0;
		border-radius: 0;
		background: none;
		color: var(--text);
		font-weight: 600;
		text-align: start;
		cursor: pointer;
		transition: background-color 150ms ease-out;

		&:focus-visible {
			outline-offset: -3px;
		}

		&[aria-busy='true'] {
			background: var(--link-tint);
			cursor: progress;
		}

		& :global(svg) {
			flex: none;
			inline-size: 1.25rem;
			block-size: 1.25rem;
			margin-inline-start: auto;
			color: var(--link);
		}
	}

	.hod {
		padding: 0.1rem 0.5rem;
		border-radius: 6px;
		background: var(--link-tint);
		color: var(--link);
		font-size: 0.8125rem;
		font-weight: 700;
	}

	@media (hover: hover) {
		button:hover {
			background: var(--link-tint);
		}
	}

	@media (prefers-reduced-motion: no-preference) {
		button :global(svg) {
			transition: translate 220ms ease-out;
		}

		button:is(:hover, :focus-visible) :global(svg) {
			translate: 3px 0;
		}
	}
</style>
