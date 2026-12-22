<script lang="ts">
	import CalendarDays from '@lucide/svelte/icons/calendar-days';
	import List from '@lucide/svelte/icons/list';
	import { page } from '$app/state';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();
</script>

<nav aria-label="Pages">
	<a href="/" aria-current={page.url.pathname === '/' ? 'page' : undefined}><List /> Events</a>
	<a href="/calendar" aria-current={page.url.pathname === '/calendar' ? 'page' : undefined}>
		<CalendarDays /> Calendar
	</a>
</nav>
{@render children()}

<style>
	nav {
		display: flex;
		gap: 0.25rem;
		margin-block: -2rem 1.5rem;
		border-block-end: 1px solid var(--line);
	}

	a {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		min-block-size: 48px;
		padding-inline: 1rem;
		border-block-end: 3px solid transparent;
		font-weight: 700;
		text-decoration: none;

		&[aria-current] {
			border-block-end-color: var(--link);
		}

		&:focus-visible {
			outline-offset: -3px;
		}

		& :global(svg) {
			inline-size: 1.25rem;
			block-size: 1.25rem;
		}
	}

	@media (hover: hover) {
		a:hover {
			background: var(--link-tint);
		}
	}
</style>
