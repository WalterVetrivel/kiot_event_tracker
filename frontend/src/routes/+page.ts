import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	try {
		const response = await fetch('/api/health');
		return { connected: response.ok };
	} catch {
		return { connected: false };
	}
};
