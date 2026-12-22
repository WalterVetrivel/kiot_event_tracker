import { goto } from '$app/navigation';
import type { components } from './api-types.ts';

type Schemas = components['schemas'];
export type Me = Schemas['Me'];
export type DepartmentPeople = Schemas['DepartmentPeople'];

/** What went wrong, in words that can be shown to the person. */
export class ApiError extends Error {
	constructor(
		readonly status: number,
		readonly code: string,
		message: string,
		readonly fields: Record<string, string> = {}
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
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
	const { method = 'GET', body, fetch: send = fetch, allowSignedOut = false } = options;

	let response: Response;
	try {
		response = await send(`/api${path}`, {
			method,
			headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
			body: body === undefined ? undefined : JSON.stringify(body)
		});
	} catch {
		throw new ApiError(0, 'offline', 'The app is not answering. Start it again, then try once more.');
	}

	if (response.ok) return (response.status === 204 ? undefined : await response.json()) as T;

	const problem = await response.json().then(
		(data) => data?.error,
		() => undefined
	);
	const error = new ApiError(
		response.status,
		problem?.code ?? 'request_failed',
		problem?.message ?? 'Something went wrong. Try again.',
		problem?.fields
	);
	if (error.status === 401 && !allowSignedOut) {
		await goto(signInPath(location.pathname + location.search), { invalidateAll: true });
	}
	throw error;
}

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
