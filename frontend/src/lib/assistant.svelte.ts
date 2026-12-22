import { invalidate } from '$app/navigation';
import {
	ApiError,
	api,
	messageOf,
	stream,
	type AiStatus,
	type Chat,
	type ChatMessage,
	type Citation,
	type Proposal,
	type StagedFile
} from './api.ts';

const WIDE = matchMedia('(width >= 1100px)');
const OPEN = 'assistant';

interface Answer {
	question: string;
	files: string[];
	status: string;
	text: string;
}

/** The chat, shared by the side panel on wide screens and the drawer on narrow ones. */
class Assistant {
	/** Whether there is room beside the page. */
	wide = $state(WIDE.matches);
	open = $state(WIDE.matches && localStorage.getItem(OPEN) !== 'closed');
	status = $state.raw<AiStatus>();
	messages = $state.raw<ChatMessage[]>([]);
	/** Cards left over from an answer that failed. */
	waiting = $state.raw<Proposal[]>([]);
	/** What is being answered now. */
	answer = $state<Answer>();
	draft = $state('');
	files = $state<StagedFile[]>([]);
	attaching = $state(false);
	problem = $state('');
	/** Groq's limit is reached, so the other model is offered. */
	limited = $state(false);
	loaded = $state(false);
	/** Read out by screen readers. */
	said = $state('');

	#person = 0;
	#stop: AbortController | undefined;

	constructor() {
		WIDE.addEventListener('change', () => {
			this.wide = WIDE.matches;
			this.open = this.wide && localStorage.getItem(OPEN) !== 'closed';
		});
	}

	show(open = true) {
		this.open = open;
		if (!this.wide) return;
		if (open) localStorage.removeItem(OPEN);
		else localStorage.setItem(OPEN, 'closed');
	}

	/** Each person has a chat of their own, so switching person starts again. */
	async load(person: number) {
		if (this.#person === person && this.loaded) return;
		if (this.#person !== person) {
			this.stop();
			this.messages = [];
			this.waiting = [];
			this.draft = '';
			this.files = [];
			this.problem = '';
			this.loaded = false;
			this.status = undefined;
		}
		this.#person = person;
		await Promise.all([this.refresh(), this.check()]);
	}

	async refresh() {
		const person = this.#person;
		try {
			const chat = await api<Chat>('/chat');
			if (person !== this.#person) return;
			this.messages = chat.messages;
			this.waiting = chat.waiting;
			this.loaded = true;
		} catch (error) {
			this.problem = messageOf(error);
		}
	}

	/** Which models can be used now. Ollama may have been started or stopped. */
	async check() {
		const person = this.#person;
		try {
			const status = await api<AiStatus>('/ai/status');
			if (person === this.#person) this.status = status;
		} catch (error) {
			this.problem = messageOf(error);
		}
	}

	async use(mode: AiStatus['mode'], model: string | null = null) {
		if (!this.status) return;
		const before = this.status;
		this.problem = '';
		this.limited = false;
		this.status = { ...before, mode, local_model: model ?? before.local_model };
		try {
			await api('/ai/mode', { method: 'PUT', body: { mode, model } });
		} catch (error) {
			this.status = before;
			this.problem = messageOf(error);
		}
	}

	async attach(chosen: Iterable<File>) {
		this.problem = '';
		this.attaching = true;
		try {
			for (const file of chosen) {
				if (this.files.length >= 5) throw new ApiError(0, '', 'Attach up to five files at a time.');
				if (file.size > 25 * 1024 * 1024) {
					throw new ApiError(0, '', `“${file.name}” is over 25 MB. Choose a smaller one.`);
				}
				const body = new FormData();
				body.set('file', file);
				this.files.push(await api<StagedFile>('/chat/files', { method: 'POST', body }));
			}
		} catch (error) {
			this.problem = messageOf(error);
		} finally {
			this.attaching = false;
		}
	}

	async ask(question: string) {
		const text = question.trim() || (this.files.length ? 'Add this file to an event.' : '');
		if (!text || this.answer || this.attaching) return;
		const files = this.files;
		this.answer = {
			question: text,
			files: files.map((file) => file.name),
			status: 'Thinking',
			text: ''
		};
		this.draft = '';
		this.files = [];
		this.problem = '';
		this.said = '';
		this.limited = false;
		const stop = (this.#stop = new AbortController());
		try {
			const body = { text, staged_file_ids: files.map((file) => file.staged_file_id) };
			let finished = false;
			for await (const [kind, data] of stream('/chat/messages', {
				method: 'POST',
				body,
				signal: stop.signal
			})) {
				if (stop.signal.aborted) return;
				this.#receive(kind, data);
				if (kind === 'done') finished = true;
			}
			if (!finished) throw new ApiError(0, 'offline', 'The answer was cut off. Try again.');
			await this.refresh();
			this.answer = undefined;
			this.said = 'The answer is ready.';
		} catch (error) {
			if (stop.signal.aborted) return;
			this.answer = undefined;
			this.problem = messageOf(error);
			this.limited = error instanceof ApiError && error.code === 'ai_limit';
			this.#giveBack(text, files);
			await this.refresh();
		}
	}

	#receive(kind: string, data: unknown) {
		const answer = this.answer!;
		if (kind === 'status') answer.status = (data as { text: string }).text;
		else if (kind === 'text') answer.text += (data as { delta: string }).delta;
		else if (kind === 'clear') answer.text = '';
		else if (kind === 'error') {
			const { code, message } = data as { code: string; message: string };
			throw new ApiError(0, code, message);
		}
	}

	/** Nothing typed is lost when an answer fails or is stopped. */
	#giveBack(text: string, files: StagedFile[]) {
		this.draft ||= text;
		if (!this.files.length) this.files = files;
	}

	stop() {
		if (!this.answer) return;
		const { question } = this.answer;
		this.#stop?.abort();
		this.answer = undefined;
		this.draft ||= question;
	}

	async clear() {
		try {
			await api('/chat', { method: 'DELETE' });
			this.messages = [];
			this.waiting = [];
			this.problem = '';
		} catch (error) {
			this.problem = messageOf(error);
		}
	}

	/** After a card is decided, the page behind and the chat both show it. */
	async decided() {
		await Promise.all([this.refresh(), invalidate('app:events'), invalidate('app:lists')]);
	}
}

export const assistant = new Assistant();

export type Block = { kind: 'text' | 'list' | 'numbers'; lines: Piece[][] };
export type Piece = { text: string; bold?: boolean } | { cite: Citation };

/** Turns the few kinds of formatting that models use into parts to draw. Everything else stays
 * plain text, so nothing in an answer can act as HTML. */
export function parts(text: string, citations: Citation[]): Block[] {
	const blocks: Block[] = [];
	let fresh = true;
	for (const raw of text.split('\n')) {
		const line = raw.trim();
		if (!line) {
			fresh = true;
			continue;
		}
		const [, mark, rest] = /^([-*•]|\d+[.)])\s+(.*)$/.exec(line) ?? [];
		const kind = !mark ? 'text' : /\d/.test(mark) ? 'numbers' : 'list';
		const pieces = inline((rest ?? line).replace(/^#+\s+/, ''), citations);
		const last = blocks.at(-1);
		// A list may have empty lines between its items.
		if (last?.kind === kind && (kind !== 'text' || !fresh)) last.lines.push(pieces);
		else blocks.push({ kind, lines: [pieces] });
		fresh = false;
	}
	return blocks;
}

function inline(line: string, citations: Citation[]): Piece[] {
	return line
		.split(/(\*\*[^*]+\*\*|\[\d+\])/)
		.filter(Boolean)
		.map((part) => {
			const bold = /^\*\*(.+)\*\*$/.exec(part);
			if (bold) return { text: bold[1], bold: true };
			const number = /^\[(\d+)\]$/.exec(part);
			const cite = number && citations.find((each) => each.n === Number(number[1]));
			return cite ? { cite } : { text: part };
		});
}
