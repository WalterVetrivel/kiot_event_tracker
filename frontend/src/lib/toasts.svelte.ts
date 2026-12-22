export interface Toast {
	id: number;
	text: string;
	kind: 'done' | 'problem';
}

/** Short messages such as "Event saved". The page itself must always show the result too. */
class Toasts {
	list = $state<Toast[]>([]);
	#nextId = 1;

	show(text: string, kind: Toast['kind'] = 'done') {
		this.list.push({ id: this.#nextId++, text, kind });
	}

	remove(id: number) {
		this.list = this.list.filter((toast) => toast.id !== id);
	}
}

export const toasts = new Toasts();
