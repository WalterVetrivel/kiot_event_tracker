import type { HandleClientError } from '@sveltejs/kit/hooks';
import { ApiError } from '#lib/api.ts';

/** Shows our own messages on the error page. Anything unexpected keeps SvelteKit's. */
export const handleError: HandleClientError = ({ kind, error }) => {
	if (error instanceof ApiError) return { status: error.status || 503, message: error.message };
	if (kind === 'unknown') {
		console.error(error);
		return { message: 'Something went wrong. Try again.' };
	}
};
