import { redirect } from '@sveltejs/kit';
import { api, signInPath, type Category, type Choice, type Department, type Faculty } from '#lib/api.ts';
import type { LayoutLoad } from './$types';

/** Every page in this folder needs a signed-in person and the lists to choose from. */
export const load: LayoutLoad = async ({ parent, url, untrack, fetch, depends }) => {
	depends('app:lists');
	const { me } = await parent();
	if (!me) redirect(307, untrack(() => signInPath(url.pathname + url.search)));
	const [departments, clubs, categories, faculty, years] = await Promise.all([
		api<Department[]>('/departments', { fetch }),
		api<Choice[]>('/clubs', { fetch }),
		api<Category[]>('/categories', { fetch }),
		api<Faculty[]>('/faculty', { fetch }),
		api<number[]>('/academic-years', { fetch })
	]);
	return { me, lists: { departments, clubs, categories, faculty, years } };
};
