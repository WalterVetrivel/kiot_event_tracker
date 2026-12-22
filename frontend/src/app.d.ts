// See https://svelte.dev/docs/kit/types#app.d.ts
// for information about these interfaces
declare global {
	namespace App {
		// interface Error {}
		// interface Locals {}
		// interface PageData {}
		interface PageState {
			/** Opens the event at this step, such as from a "Review" button in a list. */
			step?: 'review' | 'team' | 'edit';
		}
		// interface Platform {}
	}
}

// Newer browser features that TypeScript and Svelte do not describe yet.
declare global {
	interface Document {
		ariaNotify?(text: string): void;
	}
}

declare module 'svelte/elements' {
	interface HTMLButtonAttributes {
		interestfor?: string;
	}
}

export {};
