/** A list that opens under a text box. Focus stays in the box, and the arrow keys move in the list. */
export class Dropdown {
	open = $state(false);
	/** The option the arrow keys have reached, or -1 for none. */
	active = $state(-1);

	readonly #count: () => number;
	readonly #choose: (index: number) => void;

	constructor(count: () => number, choose: (index: number) => void) {
		this.#count = count;
		this.#choose = choose;
	}

	show(active = -1) {
		this.open = true;
		this.active = active;
	}

	close() {
		this.open = false;
		this.active = -1;
	}

	keydown = (event: KeyboardEvent) => {
		if (event.isComposing) return;
		const last = this.#count() - 1;
		switch (event.key) {
			case 'ArrowDown':
				if (!this.open) this.show(0);
				else this.active = this.active >= last ? 0 : this.active + 1;
				break;
			case 'ArrowUp':
				if (!this.open) this.show(last);
				else this.active = this.active <= 0 ? last : this.active - 1;
				break;
			case 'Enter':
				if (!this.open || this.active < 0 || this.active > last) return;
				this.#choose(this.active);
				break;
			case 'Escape':
				// Closes only the list, not the modal around it.
				if (!this.open) return;
				this.close();
				break;
			default:
				return;
		}
		event.preventDefault();
	};

	/** Keeps the list on the page in step, above everything else, and as wide as its box. */
	attach = (list: HTMLElement) => {
		$effect(() => {
			if (!this.open) {
				if (list.matches(':popover-open')) list.hidePopover();
				return;
			}
			// For browsers that cannot place it with CSS alone.
			const box = list.previousElementSibling!.getBoundingClientRect();
			list.style.setProperty('--top', `${box.bottom}px`);
			list.style.setProperty('--left', `${box.left}px`);
			list.style.setProperty('--width', `${box.width}px`);
			if (!list.matches(':popover-open')) list.showPopover();
		});
		$effect(() => {
			if (this.active < 0) return;
			list.querySelector('[data-active="true"]')?.scrollIntoView({ block: 'nearest' });
		});
	};
}
