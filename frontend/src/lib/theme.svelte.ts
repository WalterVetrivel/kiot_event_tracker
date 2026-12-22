import { MediaQuery } from 'svelte/reactivity';

export type Scheme = 'light' | 'dark';

const KEY = 'color-scheme';

function readChoice(): Scheme | null {
	try {
		const saved = localStorage.getItem(KEY);
		return saved === 'light' || saved === 'dark' ? saved : null;
	} catch {
		return null;
	}
}

/** Follows the laptop's own setting until the person chooses otherwise. */
class Theme {
	#laptopIsDark = new MediaQuery('prefers-color-scheme: dark', false);
	#choice = $state<Scheme | null>(readChoice());

	get current(): Scheme {
		return this.#choice ?? (this.#laptopIsDark.current ? 'dark' : 'light');
	}

	toggle() {
		const next: Scheme = this.current === 'dark' ? 'light' : 'dark';
		const laptop: Scheme = this.#laptopIsDark.current ? 'dark' : 'light';
		// Going back to the laptop's own setting clears the choice, so later changes
		// to that setting are followed again.
		this.#choice = next === laptop ? null : next;
		try {
			if (this.#choice) localStorage.setItem(KEY, this.#choice);
			else localStorage.removeItem(KEY);
		} catch {
			// The theme still changes for this visit if the browser blocks storage.
		}
		this.apply();
	}

	/** Picks up a choice made in another tab. */
	reload() {
		this.#choice = readChoice();
		this.apply();
	}

	private apply() {
		const meta = document.querySelector<HTMLMetaElement>('meta[name="color-scheme"]');
		if (meta) meta.content = this.#choice ?? 'light dark';
	}
}

export const theme = new Theme();
