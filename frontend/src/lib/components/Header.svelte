<script lang="ts">
	import ArrowLeftRight from '@lucide/svelte/icons/arrow-left-right';
	import CalendarDays from '@lucide/svelte/icons/calendar-days';
	import FileText from '@lucide/svelte/icons/file-text';
	import List from '@lucide/svelte/icons/list';
	import MessageCircle from '@lucide/svelte/icons/message-circle';
	import Plus from '@lucide/svelte/icons/plus';
	import Search from '@lucide/svelte/icons/search';
	import X from '@lucide/svelte/icons/x';
	import { tick } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { adding } from '#lib/adding.svelte.ts';
	import { ApiError, api, type Me } from '#lib/api.ts';
	import { assistant } from '#lib/assistant.svelte.ts';
	import logo from '#lib/assets/logo.png';
	import { toasts } from '#lib/toasts.svelte.ts';
	import Button from './Button.svelte';
	import SiteSearch from './SiteSearch.svelte';
	import ThemeButton from './ThemeButton.svelte';

	let { me }: { me: Me | null } = $props();

	const PAGES = [
		{ href: '/', name: 'Events', icon: List },
		{ href: '/calendar', name: 'Calendar', icon: CalendarDays },
		{ href: '/reports', name: 'Reports', icon: FileText }
	];

	/** A saved report is still under Reports. */
	const current = (href: string) => {
		const { pathname } = page.url;
		if (pathname === href) return 'page';
		return href !== '/' && pathname.startsWith(`${href}/`) ? 'true' : undefined;
	};

	let leaving = $state(false);
	/** On phones the search box takes the place of the links while it is used. */
	let searching = $state(false);
	let search = $state<SiteSearch>();

	async function startSearch() {
		searching = true;
		await tick();
		search?.focus();
	}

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
	<a class="home" href="/">
		<img src={logo} alt="" width="48" height="48" />
		<span>KIOT Event Tracker</span>
	</a>
	{#if me && page.route.id?.startsWith('/(app)')}
		<div class={['tools', { searching }]}>
			<nav aria-label="Pages">
				{#each PAGES as { href, name, icon: Icon } (href)}
					<a {href} aria-current={current(href)}><Icon /> {name}</a>
				{/each}
			</nav>
			<div class="search"><SiteSearch bind:this={search} onleave={() => (searching = false)} /></div>
			<div class="toggle">
				<Button
					icon={searching ? X : Search}
					motion={searching ? 'turn' : 'grow'}
					variant="header"
					label={searching ? 'Close search' : 'Search'}
					onclick={() => (searching ? (searching = false) : startSearch())}
				/>
			</div>
			<div class="add">
				<Button
					icon={Plus}
					motion="turn"
					variant="main"
					iconOnlyOnPhones
					onclick={() => adding.show()}
				>
					Add event
				</Button>
			</div>
			<div class="ask">
				<Button
					icon={MessageCircle}
					motion="tilt"
					variant="header"
					aria-expanded={assistant.open}
					onclick={() => assistant.show(!assistant.open)}
				>
					Assistant
				</Button>
			</div>
		</div>
	{/if}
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
				label="Switch person"
				progress={leaving ? 'working' : 'idle'}
				onclick={switchPerson}
			/>
		{/if}
		<ThemeButton />
	</div>
</header>

<style>
	header {
		position: sticky;
		inset-block-start: 0;
		z-index: 3;
		display: flex;
		align-items: center;
		gap: 0 1.25rem;
		min-block-size: 64px;
		padding-inline: clamp(1rem, 4vw, 2rem);
		background: var(--header);
		color: var(--on-header);
	}

	a {
		border-radius: 8px;
		color: inherit;
		text-decoration: none;

		&:focus-visible {
			outline-color: currentColor;
			outline-offset: 0;
		}
	}

	.home {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		font-family: var(--heading-font);
		font-size: 1.0625rem;
		font-weight: 600;
		line-height: 1.1;

		&:hover span {
			text-decoration: underline;
			text-underline-offset: 4px;
		}
	}

	img {
		flex: none;
	}

	.tools {
		display: flex;
		flex: 1;
		align-items: center;
		gap: 0.75rem;
		min-inline-size: 0;
	}

	nav {
		display: flex;
		gap: 0.25rem;

		a {
			display: flex;
			align-items: center;
			gap: 0.4rem;
			min-block-size: 40px;
			padding-inline: 0.75rem;
			font-weight: 700;

			&[aria-current] {
				background: var(--on-header);
				color: #20409a;
			}

			& :global(svg) {
				inline-size: 1.15rem;
				block-size: 1.15rem;
			}
		}
	}

	.search {
		flex: 1 1 10rem;
		max-inline-size: 26rem;
		margin-inline-start: auto;
	}

	.add,
	.ask {
		flex: none;
	}

	.ask :global([aria-expanded='true']) {
		background: var(--header-hover);
	}

	.toggle {
		display: none;
	}

	.right {
		display: flex;
		align-items: center;
		gap: 0.25rem;
		margin-inline-start: auto;
	}

	p {
		white-space: nowrap;
		margin-inline-end: 0.25rem;
		font-size: 0.9375rem;
		line-height: 1.25;
		text-align: end;

		strong,
		span {
			display: block;
		}

		span {
			font-size: 0.8125rem;
		}
	}

	@media (hover: hover) {
		nav a:not([aria-current]):hover {
			background: var(--header-hover);
		}
	}

	/* One row needs room for the search box, so the app's name goes first and then the words on
	   the buttons. */
	@media (1100px <= width < 1500px) {
		header:has(p) .home span {
			position: absolute;
			inline-size: 1px;
			block-size: 1px;
			overflow: hidden;
			clip-path: inset(50%);
		}
	}

	@media (1100px <= width < 1260px) {
		:is(.add, .ask) :global(.button) {
			gap: 0;
			inline-size: 44px;
			padding: 0;
		}

		:is(.add, .ask) :global(.button span) {
			position: absolute;
			inline-size: 1px;
			block-size: 1px;
			overflow: hidden;
			clip-path: inset(50%);
		}
	}

	/* Two rows. The first scrolls away and the second, with the tools, stays. */
	@media (width < 1100px) {
		header:has(.tools) {
			inset-block-start: -64px;
			flex-wrap: wrap;
		}

		.home,
		.right {
			block-size: 64px;
		}

		.tools {
			order: 1;
			flex: 1 0 100%;
			block-size: 56px;
		}
	}

	@media (width < 640px) {
		/* The name takes the place of the app's name, beside the logo. */
		header:has(p) .home span {
			position: absolute;
			inline-size: 1px;
			block-size: 1px;
			overflow: hidden;
			clip-path: inset(50%);
		}

		.tools {
			gap: 0.25rem;
			margin-inline: -0.4rem;
		}

		nav {
			gap: 0;

			a {
				padding-inline: 0.55rem;
				font-size: 0.9375rem;

				& :global(svg) {
					display: none;
				}
			}
		}

		.toggle {
			display: block;
			margin-inline-start: auto;
		}

		.tools:not(.searching) .search,
		.searching :is(nav, .add),
		/* On phones, a round button at the bottom opens the assistant. */
		.ask {
			display: none;
		}
	}
</style>
