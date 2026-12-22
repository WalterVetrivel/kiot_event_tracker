import { ApiError, api, type Me } from '#lib/api.ts';
import { loadTemporal } from '#lib/dates.ts';
import type { LayoutLoad } from './$types';

// The app runs only in the browser, and FastAPI supplies all data.
export const ssr = false;

export const load: LayoutLoad = async ({ fetch }) => {
	await loadTemporal();
	try {
		return { me: await api<Me>('/auth/me', { fetch, allowSignedOut: true }), problem: null };
	} catch (error) {
		const signedOut = error instanceof ApiError && error.status === 401;
		const message = error instanceof Error ? error.message : 'Something went wrong. Try again.';
		return { me: null, problem: signedOut ? null : message };
	}
};
