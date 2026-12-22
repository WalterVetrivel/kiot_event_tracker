import { error } from '@sveltejs/kit';
import { api, type EventList } from '#lib/api.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent, params, fetch, depends }) => {
	depends('app:events');
	const { lists } = await parent();
	const person = lists.faculty.find((each) => String(each.id) === params.id);
	if (!person) error(404, 'This person is not in the faculty list.');
	const path = `/events?faculty=${person.id}`;
	const [leadingPath, helpingPath] = [`${path}&role=in_charge`, `${path}&role=member`];
	const [leading, helping] = await Promise.all([
		api<EventList>(leadingPath, { fetch }),
		api<EventList>(helpingPath, { fetch })
	]);
	return {
		person,
		leading: { list: leading, path: leadingPath },
		helping: { list: helping, path: helpingPath }
	};
};
