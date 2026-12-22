import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page, type TestInfo } from '@playwright/test';
import { day, signIn, unique } from './helpers.ts';

/** The chat belongs to a person, so tests that run together sign in as different people. */
const HODS = {
	desktop: ['Dr. Senthil Vel', 'Dr. Ramesh Kannan', 'Dr. Gopal Krishnan', 'Dr. Revathi Mohan'],
	phone: ['Dr. Lakshmi Venkat', 'Dr. Janaki Iyer', 'Dr. Naveen Chandran', 'Dr. Meena Raghavan']
};

async function start(page: Page, { project }: TestInfo, number: number) {
	await signIn(page, HODS[project.name as 'desktop' | 'phone'][number]);
	await page.request.delete('/api/chat');
	await page.request.put('/api/ai/mode', { data: { mode: 'groq' } });
	await page.reload();
	return openAssistant(page);
}

/** On wide screens the assistant is already open. */
async function openAssistant(page: Page) {
	const opener = page.getByRole('button', { name: 'Open assistant' });
	const box = page.getByRole('textbox', { name: 'Ask about events' });
	await expect(opener.or(box)).toBeVisible();
	if (await opener.isVisible()) await opener.click();
	await expect(page.getByRole('button', { name: 'Ask', exact: true })).toBeEnabled();
	return box;
}

async function addEvent(page: Page, title: string) {
	const { department } = await (await page.request.get('/api/auth/me')).json();
	const response = await page.request.post('/api/events', {
		data: { title, start_date: day(12), end_date: day(12), department_ids: [department.id] }
	});
	expect(response.ok()).toBe(true);
	return (await response.json()) as { id: number; version: number };
}

const read = async (page: Page, id: number) =>
	(await page.request.get(`/api/events/${id}`)).json();

test('an answer shows its sources, and a limit offers Ollama', async ({ page }, info) => {
	const box = await start(page, info, 0);
	const chat = page.getByRole('region', { name: 'Chat' });
	// Sample files are read in the background when the app first starts.
	await expect
		.poll(async () => {
			await box.fill('Which students asked for a longer session?');
			await box.press('Enter');
			await expect(page.getByRole('button', { name: 'Ask', exact: true })).toBeVisible();
			return chat.getByRole('button', { name: /^Source 1/ }).count();
		}, { timeout: 25_000 })
		.toBeGreaterThan(0);
	await expect(chat.getByText('It was useful.').last()).toBeVisible();
	await expect(chat.getByText('<b>Not HTML</b>').last()).toBeVisible();
	await chat.getByRole('button', { name: /^Source 1/ }).last().click();
	const source = page.getByRole('group', { name: 'Source 1' });
	await expect(source.getByRole('link', { name: /^Open file, page 1/ })).toBeVisible();
	const { violations } = await new AxeBuilder({ page }).analyze();
	expect(violations).toEqual([]);
	await source.getByRole('link', { name: 'Open event' }).click();
	await expect(page.getByRole('dialog').getByRole('heading', { name: 'Files', exact: true })).toBeVisible();
	await page.keyboard.press('Escape');

	await openAssistant(page);
	await box.fill('What happened at the limit?');
	await box.press('Enter');
	await expect(page.getByText("Groq's limit is reached")).toBeVisible();
	await expect(box).toHaveValue('What happened at the limit?');
	await page.getByRole('button', { name: 'Answer with Ollama' }).click();
	await expect(chat.getByText('small-model:4b')).toBeVisible();
	await expect(page.getByRole('radio', { name: 'Ollama' })).toBeChecked();
	await expect(page.getByText('Nothing leaves this laptop.')).toBeVisible();
	// The choice is remembered.
	await page.reload();
	await openAssistant(page);
	await expect(page.getByRole('radio', { name: 'Ollama' })).toBeChecked();
	await page.getByRole('radio', { name: 'Groq' }).check();

	await page.getByRole('button', { name: 'Clear chat' }).click();
	await page.getByRole('group', { name: 'Clear chat' }).getByRole('button', { name: 'Clear chat' }).click();
	await expect(chat.getByText('Ask about events and what is inside')).toBeVisible();
});

test('changes wait for approval, and an old card can be prepared again', async ({ page }, info) => {
	const box = await start(page, info, 1);
	const title = unique('Assistant Event');
	const { id, version } = await addEvent(page, title);
	await box.fill(`Change the venue of event ${id} to “Lab 7”`);
	await box.press('Enter');
	const card = page.getByRole('group', { name: `Change “${title}”` });
	await expect(card.getByText('Lab 7')).toBeVisible();
	expect((await read(page, id)).venue).toBeNull();

	// Someone else changes the event first.
	await page.request.patch(`/api/events/${id}`, { data: { version, venue: 'Lab 1' } });
	await card.getByRole('button', { name: 'Approve' }).click();
	await expect(card.getByRole('alert')).toBeVisible();
	await card.getByRole('button', { name: 'Prepare again' }).click();
	await expect(card.getByText('Rejected. Nothing changed.')).toBeVisible();
	await box.fill(`Change the venue of event ${id} to “Lab 7”`);
	await expect(page.getByRole('button', { name: 'Ask', exact: true })).toBeVisible();
	await box.press('Enter');
	await expect(card).toHaveCount(2);
	await expect(card.last().getByText('Lab 1')).toBeVisible();
	const { violations } = await new AxeBuilder({ page }).analyze();
	expect(violations).toEqual([]);
	await card.last().getByRole('button', { name: 'Approve' }).dblclick();
	await expect(card.last().getByText('Approved')).toBeVisible();
	const after = await read(page, id);
	expect(after.venue).toBe('Lab 7');

	await box.fill(`Delete event ${id}`);
	await box.press('Enter');
	const remove = page.getByRole('group', { name: `Delete “${title}”` });
	await remove.getByRole('button', { name: 'Reject' }).click();
	await expect(remove.getByText('Rejected. Nothing changed.')).toBeVisible();
	expect((await read(page, id)).version).toBe(after.version);
});

test('a new event can be edited before it is approved', async ({ page }, info) => {
	const box = await start(page, info, 2);
	const title = unique('Prepared Event');
	await box.fill(`Add an event called “${title}”`);
	await box.press('Enter');
	const card = page.getByRole('group', { name: new RegExp(title) });
	await card.getByRole('button', { name: 'Edit first' }).click();
	const form = page.getByRole('dialog', { name: 'Check the new event' });
	await expect(form.getByLabel('Title')).toHaveValue(title);
	await expect(form.getByLabel('Start date')).toHaveValue('2027-03-10');
	await form.getByLabel(/^Venue/).fill('Open Air Stage');
	await form.getByRole('button', { name: 'Add event' }).click();
	const team = page.getByRole('dialog', { name: title });
	await expect(team.getByText('Open Air Stage')).toBeVisible();
});

test('an attached file reaches the event only after approval', async ({ page }, info) => {
	const box = await start(page, info, 3);
	const title = unique('Event With File');
	const { id } = await addEvent(page, title);
	await page.locator('input[type=file]').setInputFiles({
		name: 'notes.txt',
		mimeType: 'text/plain',
		buffer: Buffer.from('plain')
	});
	await expect(page.getByRole('alert')).toBeVisible();
	await page.locator('input[type=file]').setInputFiles({
		name: 'circular.png',
		mimeType: 'image/png',
		buffer: await page.screenshot()
	});
	await expect(page.getByRole('button', { name: 'Remove circular.png' })).toBeVisible();
	await box.fill(`Add this circular to event ${id}`);
	await box.press('Enter');
	const card = page.getByRole('group', { name: new RegExp(title) });
	await expect(card.getByText('circular.png')).toBeVisible();
	expect((await read(page, id)).documents).toHaveLength(0);
	await card.getByRole('button', { name: 'Approve' }).click();
	await expect(card.getByText('Approved')).toBeVisible();
	expect((await read(page, id)).documents).toHaveLength(1);

	// Stopping gives the question back.
	await box.fill('Please take your time');
	await box.press('Enter');
	await page.getByRole('button', { name: 'Stop' }).click();
	await expect(box).toHaveValue('Please take your time');
});
