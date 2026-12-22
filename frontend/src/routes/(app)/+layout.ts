import { redirect } from '@sveltejs/kit';
import { signInPath } from '#lib/api.ts';
import type { LayoutLoad } from './$types';

/** Every page in this folder needs a signed-in person. */
export const load: LayoutLoad = async ({ parent, url, untrack }) => {
	const { me } = await parent();
	if (!me) redirect(307, untrack(() => signInPath(url.pathname + url.search)));
	return { me };
};
