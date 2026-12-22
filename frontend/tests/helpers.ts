import { expect, type Browser, type Page } from '@playwright/test';

/** A day counted from today in India, as YYYY-MM-DD. */
export function day(fromToday: number): string {
	const date = new Date(Date.now() + fromToday * 24 * 60 * 60 * 1000);
	return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(date);
}

/** Tests share one database, also between runs, so every event gets a title of its own. */
export const unique = (title: string) =>
	`${title} ${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;

export async function signIn(page: Page, name: string, path = '/') {
	await page.goto('/sign-in');
	const people = await (await page.request.get('/api/auth/people')).json();
	const person = people
		.flatMap((department: { people: { id: number; name: string }[] }) => department.people)
		.find((each: { name: string }) => each.name === name);
	const response = await page.request.post('/api/auth/login', { data: { user_id: person.id } });
	expect(response.ok()).toBe(true);
	await page.goto(path);
}

/** Another person, in a browser of their own. */
export async function another(browser: Browser, like: Page, name: string, path = '/') {
	const context = await browser.newContext({
		baseURL: 'http://localhost:8765',
		viewport: like.viewportSize()
	});
	const page = await context.newPage();
	await signIn(page, name, path);
	return page;
}

/** Adds an event through the API, for tests about what happens later. */
export async function addEvent(page: Page, title: string, start: number, days = 1) {
	const response = await page.request.post('/api/events', {
		data: {
			title,
			start_date: day(start),
			end_date: day(start + days - 1),
			department_ids: [1]
		}
	});
	expect(response.ok()).toBe(true);
	return (await response.json()) as { id: number; version: number };
}

export async function idOf(page: Page, title: string): Promise<number> {
	const response = await page.request.get('/api/events', { params: { q: title } });
	return (await response.json()).items[0].id;
}

export const HOD = 'Mr. T. Karthikeyan';
export const KARTHIK = 'Karthik Subramani';
export const DIVYA = 'Divya Natarajan';
