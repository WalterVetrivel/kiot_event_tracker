import { redirect } from '@sveltejs/kit';
import { goto } from '$app/navigation';
import type { components } from './api-types.ts';

type Schemas = components['schemas'];
export type Me = Schemas['Me'];
export type DepartmentPeople = Schemas['DepartmentPeople'];
export type Choice = Schemas['Ref'];
export type Department = Schemas['DepartmentEntry'];
export type Category = Schemas['CategoryEntry'];
export type Faculty = Schemas['FacultyEntry'];
export type EventInfo = Schemas['EventOut'];
export type EventList = Schemas['EventList'];
export type EventDetails = Schemas['EventDetails'];
export type Queue = Schemas['Queue'];
export type CalendarEvent = Schemas['CalendarEvent'];
export type ActivityEntry = Schemas['ActivityOut'];
export type DocumentInfo = Schemas['DocumentOut'];
export type DocumentText = Schemas['DocumentText'];
export type DocumentPage = Schemas['PageOut'];
export type FileType = DocumentInfo['type'];
export type ResourcePerson = Schemas['ResourcePersonOut'];
export type NewEvent = Schemas['NewEvent'];
export type AiStatus = Schemas['AiStatus'];
export type AiChoice = Schemas['AiChoice'];
export type Chat = Schemas['Chat'];
export type ChatMessage = Schemas['MessageOut'];
export type Citation = Schemas['Citation'];
export type Proposal = Schemas['ProposalOut'];
export type StagedFile = Schemas['StagedFileOut'];
export type Conditions = Schemas['Conditions'];
export type ReportSummary = Schemas['ReportSummary'];
export type Report = Schemas['ReportOut'];
export type ReportSource = Schemas['Source'];

/** What went wrong, in words that can be shown to the person. */
export class ApiError extends Error {
	constructor(
		readonly status: number,
		readonly code: string,
		message: string,
		readonly fields: Record<string, string> = {},
		/** The event as it is now, when someone else changed it first. */
		readonly current?: EventDetails
	) {
		super(message);
	}
}

interface Options {
	method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
	body?: unknown;
	/** Pass SvelteKit's own fetch inside load functions. */
	fetch?: typeof fetch;
	/** Handle a missing session here instead of opening the sign-in screen. */
	allowSignedOut?: boolean;
	signal?: AbortSignal;
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
	const response = await request(path, options);
	return (response.status === 204 ? undefined : await response.json()) as T;
}

/** The parts of an answer as the server sends them. EventSource cannot send a question. */
export async function* stream(path: string, options: Options): AsyncGenerator<[string, unknown]> {
	const response = await request(path, options);
	const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
	let text = '';
	while (true) {
		const { done, value } = await reader.read();
		if (done) return;
		const blocks = (text + value).split('\n\n');
		text = blocks.pop()!;
		for (const block of blocks) {
			const [, kind, data] = /^event: (.*)\ndata: (.*)$/.exec(block) ?? [];
			if (kind) yield [kind, JSON.parse(data)];
		}
	}
}

async function request(path: string, options: Options): Promise<Response> {
	const { method = 'GET', body, fetch: send = fetch, allowSignedOut = false, signal } = options;

	const isJson = body !== undefined && !(body instanceof FormData);
	let response: Response;
	try {
		response = await send(`/api${path}`, {
			method,
			headers: isJson ? { 'Content-Type': 'application/json' } : undefined,
			body: isJson ? JSON.stringify(body) : (body as FormData | undefined),
			signal
		});
	} catch (error) {
		if (signal?.aborted) throw error;
		throw new ApiError(0, 'offline', 'The app is not answering. Start it again, then try once more.');
	}

	if (response.ok) return response;

	const problem = await response.json().then(
		(data) => data?.error,
		() => undefined
	);
	const error = new ApiError(
		response.status,
		problem?.code ?? 'request_failed',
		problem?.message ?? 'Something went wrong. Try again.',
		problem?.fields,
		problem?.current
	);
	if (error.status === 401 && !allowSignedOut) {
		const signIn = signInPath(location.pathname + location.search);
		if (options.fetch) redirect(307, signIn);
		await goto(signIn, { invalidateAll: true });
	}
	throw error;
}

export const messageOf = (error: unknown) =>
	error instanceof ApiError ? error.message : 'Something went wrong. Try again.';

export function signInPath(next: string): string {
	return next === '/' ? '/sign-in' : `/sign-in?next=${encodeURIComponent(next)}`;
}

/** Only addresses inside this app are followed after signing in. */
export function safeNext(next: string | null, origin: string): string {
	if (!next) return '/';
	try {
		const url = new URL(next, origin);
		return url.origin === origin ? url.pathname + url.search : '/';
	} catch {
		return '/';
	}
}
