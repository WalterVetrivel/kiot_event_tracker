import { error } from '@sveltejs/kit';
import { ApiError, api, type Report } from '#lib/api.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent, params, fetch, depends }) => {
	depends('app:reports');
	await parent();
	try {
		return { report: await api<Report>(`/reports/${encodeURIComponent(params.id)}`, { fetch }) };
	} catch (problem) {
		if (problem instanceof ApiError && [404, 422].includes(problem.status)) {
			error(404, 'This report does not exist, or it belongs to someone else.');
		}
		throw problem;
	}
};
