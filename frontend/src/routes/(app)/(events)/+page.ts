import { api, type EventList, type Queue } from '#lib/api.ts';
import { eventsQuery, readFilters } from '#lib/filters.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent, url, fetch, depends }) => {
	depends('app:events');
	const filters = readFilters(url);
	const { me } = await parent();
	const own = me.is_hod ? 'department' : 'mine';
	const upcomingPath = eventsQuery(filters, own, { when: 'upcoming' });
	const pastPath = eventsQuery(filters, own, { when: 'past' });

	const [upcoming, past, incomplete, queue, sent] = await Promise.all([
		api<EventList>(upcomingPath, { fetch }),
		api<EventList>(pastPath, { fetch }),
		api<EventList>(`/events?scope=${own}&when=past&missing=any&page_size=1`, { fetch }),
		me.is_hod ? api<Queue>('/events/queue', { fetch }) : null,
		me.is_hod ? null : api<EventList>('/events?scope=sent&page_size=100', { fetch })
	]);
	return {
		filters,
		upcoming: { list: upcoming, path: upcomingPath },
		past: { list: past, path: pastPath },
		incomplete: incomplete.total,
		queue,
		sent: sent?.items ?? []
	};
};
