import { api, type ReportSummary } from '#lib/api.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent, fetch, depends }) => {
	depends('app:reports');
	await parent();
	return { reports: await api<ReportSummary[]>('/reports', { fetch }) };
};
