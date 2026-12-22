<script lang="ts">
	import ArrowLeftRight from '@lucide/svelte/icons/arrow-left-right';
	import { goto } from '$app/navigation';
	import { ApiError, api, type Me } from '#lib/api.ts';
	import logo from '#lib/assets/logo.png';
	import { toasts } from '#lib/toasts.svelte.ts';
	import Button from './Button.svelte';
	import ThemeButton from './ThemeButton.svelte';

	let { me }: { me: Me | null } = $props();

	let leaving = $state(false);

	async function switchPerson() {
		leaving = true;
		try {
			await api('/auth/logout', { method: 'POST' });
			await goto('/sign-in', { invalidateAll: true });
		} catch (error) {
			toasts.show(error instanceof ApiError ? error.message : 'Try again.', 'problem');
		} finally {
			leaving = false;
		}
	}
</script>

<header>
	<a href="/">
		<img src={logo} alt="" width="48" height="48" />
		<span>KIOT Event Tracker</span>
	</a>
	<div class="right">
		{#if me}
			<p>
				<strong>{me.name}</strong>
				<span>{me.is_hod ? 'HOD' : 'Faculty'}, {me.department.code}</span>
			</p>
			<Button
				icon={ArrowLeftRight}
				motion="forward"
				variant="header"
				iconOnlyOnPhones
				progress={leaving ? 'working' : 'idle'}
				workingText="Signing out"
				onclick={switchPerson}
			>
				Switch person
			</Button>
		{/if}
		<ThemeButton />
	</div>
</header>

<style>
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		padding: 0.5rem clamp(1rem, 4vw, 2rem);
		background: var(--header);
		color: var(--on-header);
	}

	a {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		border-radius: 6px;
		color: inherit;
		font-size: 1.25rem;
		font-weight: 800;
		line-height: 1.1;
		text-decoration: none;

		&:hover span {
			text-decoration: underline;
			text-underline-offset: 4px;
		}

		&:focus-visible {
			outline-color: currentColor;
		}
	}

	img {
		flex: none;
	}

	.right {
		display: flex;
		align-items: center;
		gap: 0.25rem;
	}

	p {
		margin-inline-end: 0.5rem;
		line-height: 1.25;
		text-align: end;

		strong,
		span {
			display: block;
		}

		span {
			font-size: 0.875rem;
		}
	}

	/* On phones the name takes the place of the app's name, beside the logo. */
	@media (width < 640px) {
		header:has(p) a span {
			position: absolute;
			inline-size: 1px;
			block-size: 1px;
			overflow: hidden;
			clip-path: inset(50%);
		}
	}
</style>
