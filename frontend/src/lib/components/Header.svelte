<script lang="ts">
	import logo from '#lib/assets/logo.png';
	import ThemeButton from './ThemeButton.svelte';
</script>

<header>
	<a href="/">
		<img src={logo} alt="" width="48" height="48" />
		<span>KIOT Event Tracker</span>
	</a>
	<ThemeButton />
</header>

<style>
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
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
</style>
