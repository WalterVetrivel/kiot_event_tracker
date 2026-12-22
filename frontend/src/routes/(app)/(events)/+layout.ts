import { ApiError, api, type EventDetails } from '#lib/api.ts';
import type { LayoutLoad } from './$types';

/** The open event is in the address, so a copied link opens it and Back closes it. */
export const load: LayoutLoad = async ({ parent, url, fetch, depends }) => {
	depends('app:events');
	const id = url.searchParams.get('event');
	await parent();
	if (!id) return { event: null, eventProblem: null };
	try {
		const event = await api<EventDetails>(`/events/${encodeURIComponent(id)}`, { fetch });
		return { event, eventProblem: null };
	} catch (error) {
		if (error instanceof ApiError && [404, 422].includes(error.status)) {
			return { event: null, eventProblem: 'This event does not exist, or you cannot see it.' };
		}
		throw error;
	}
};
