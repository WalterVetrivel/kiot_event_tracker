import { ApiError, api, type DepartmentPeople } from '#lib/api.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	try {
		const departments = await api<DepartmentPeople[]>('/auth/people', { fetch });
		return { departments, listProblem: null };
	} catch (error) {
		const message = error instanceof ApiError ? error.message : 'The list could not be loaded.';
		return { departments: [], listProblem: message };
	}
};
