import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { signIn, unique } from './helpers.ts';

test('a report is made, saved, changed and deleted', async ({ page }, info) => {
	await signIn(page, info.project.name === 'phone' ? 'Hari Prasad' : 'Vignesh Raja', '/reports');
	await page.getByRole('button', { name: 'New report' }).click();
	const form = page.getByRole('dialog', { name: 'New report' });
	await form.getByRole('button', { name: 'Run report' }).click();
	await expect(form.getByLabel('Report name')).toHaveAccessibleDescription(/at least 3/);
	const name = unique('Industry speakers');
	await form.getByLabel('Report name').fill(name);
	await form.getByLabel('Event dates').selectOption('Choose dates');
	await form.getByLabel(/^From/).fill('2026-01-01');
	await form.getByLabel(/^To/).fill('2026-06-30');
	await form.getByLabel('Resource person').selectOption('Industry');
	await expect(form.getByText('2 events match')).toBeVisible();
	await form.getByRole('button', { name: 'Run report' }).click();

	await expect(page.getByRole('heading', { level: 1, name })).toBeVisible();
	await expect(page.getByRole('heading', { name: '2 events found' })).toBeVisible();
	const table = page.getByRole('region', { name: '2 events found' });
	await expect(table.getByRole('link', { name: 'Cloud Skills Workshop', exact: true })).toBeVisible();
	await expect(table.getByText('Asha Menon').first()).toBeVisible();
	await expect(page.getByText('Resource person details not confirmed')).toBeVisible();
	const { violations } = await new AxeBuilder({ page }).analyze();
	expect(violations).toEqual([]);

	for (const [button, ending] of [
		['Save as Word', '.docx'],
		['Save as Excel', '.xlsx']
	]) {
		const download = page.waitForEvent('download');
		await page.getByRole('link', { name: button }).click();
		expect((await download).suggestedFilename()).toBe(name + ending);
	}

	await table.getByRole('link', { name: 'Cloud Skills Workshop', exact: true }).click();
	await expect(page.getByRole('dialog', { name: 'Cloud Skills Workshop' })).toBeVisible();
	await page.keyboard.press('Escape');

	// The words of the files are read by the assistant's model.
	await page.getByRole('button', { name: 'Change conditions' }).click();
	const change = page.getByRole('dialog', { name: 'Change conditions' });
	await change.getByLabel('Resource person').selectOption('Any or none');
	await change
		.getByLabel('Something written in the files')
		.fill('Participants asked for a longer session');
	await expect(change.getByText('will be read')).toBeVisible();
	await change.getByRole('button', { name: 'Run report' }).click();
	await expect(page.locator('q').filter({ hasText: 'longer session' }).first()).toBeVisible({
		timeout: 25_000
	});

	await page.getByRole('button', { name: 'Delete report' }).click();
	await page
		.getByRole('dialog', { name: 'Delete this report?' })
		.getByRole('button', { name: 'Delete report' })
		.click();
	await expect(page).toHaveURL('/reports');
	await expect(page.getByRole('link', { name })).toHaveCount(0);
});

test('details from a new profile are filled in for a person to check', async ({ page }) => {
	await signIn(page, 'Mr. T. Karthikeyan');
	const title = unique('Guest Talk');
	const response = await page.request.post('/api/events', {
		data: { title, start_date: '2026-12-01', end_date: '2026-12-01', department_ids: [1] }
	});
	const { id } = await response.json();
	const paper = await page.context().newPage();
	await paper.setContent(
		`<body style="background: white; color: black; font: 40px sans-serif; margin: 60px">
			<p>Meera Pillai</p><p>Data Engineer</p><p>Brightpath Labs</p>`
	);
	const buffer = await paper.screenshot();
	await paper.close();
	await page.goto(`/?event=${id}`);
	await page.getByRole('button', { name: 'Add file: Resource person profile' }).click();
	const form = page.getByRole('dialog', { name: 'Add file' });
	await form
		.getByLabel('File', { exact: true })
		.setInputFiles({ name: 'profile.png', mimeType: 'image/png', buffer });
	await form.getByRole('button', { name: 'Add file' }).click();
	const people = page.getByRole('dialog', { name: 'Resource persons' });
	await expect(people.getByLabel('Name')).toHaveValue('Meera Pillai', { timeout: 25_000 });
	await expect(people.getByLabel(/^Organisation/)).toHaveValue('Brightpath Labs');
	await expect(people.getByLabel('Type')).toHaveValue('industry');
});
