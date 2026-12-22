import { expect, test, type Page } from '@playwright/test';
import { HOD, addEvent, signIn, unique } from './helpers.ts';

/** A picture of some words, like a photo of a printed page. */
async function picture(page: Page, words: string): Promise<Buffer> {
	const paper = await page.context().newPage();
	await paper.setContent(
		`<body style="background: white; color: black; font: 28px serif; margin: 60px">
			<h1>Report</h1><p style="max-width: 700px">${words}</p>`
	);
	const image = await paper.screenshot({ fullPage: true });
	await paper.close();
	return image;
}

test('a scan is added, read, corrected and removed', async ({ page }) => {
	test.slow();
	const title = unique('Scanned Report');
	await signIn(page, HOD);
	const { id } = await addEvent(page, title, -5);
	await page.goto(`/?event=${id}`);
	const details = page.getByRole('dialog', { name: title });
	await expect(details.getByText('Missing', { exact: true })).toHaveCount(4);

	await details.getByRole('button', { name: 'Add file: Report' }).click();
	const form = page.getByRole('dialog', { name: 'Add file' });
	await expect(form.getByLabel('Type')).toHaveValue('report');
	await form.getByRole('button', { name: 'Add file' }).click();
	await expect(form.getByLabel('File', { exact: true })).toHaveAccessibleDescription(/Choose a file/);

	const name = 'report.pdf';
	const program = Buffer.from('MZ this is really a program');
	await form
		.getByLabel('File', { exact: true })
		.setInputFiles({ name, mimeType: 'application/pdf', buffer: program });
	await form.getByRole('button', { name: 'Add file' }).click();
	await expect(form.getByText('Choose a PDF, Word, Excel')).toBeVisible();

	const buffer = await picture(page, 'Forty students built robots and tested them on a long track.');
	await form
		.getByLabel('File', { exact: true })
		.setInputFiles({ name: 'report.png', mimeType: 'image/png', buffer });
	await form.getByRole('button', { name: 'Add file' }).click();
	await expect(details.getByRole('link', { name: 'report.png' })).toBeVisible();
	await expect(details.getByText('Missing', { exact: true })).toHaveCount(3);

	// The page follows the background reading by itself. Sample files may be read first.
	await expect(details.getByText('Text read')).toBeVisible({ timeout: 45_000 });
	await details.getByRole('button', { name: 'See the text of report.png' }).click();
	const text = page.getByRole('dialog', { name: 'Text of the file' });
	const box = text.getByRole('textbox', { name: 'Text' });
	await expect(box).toHaveValue(/Forty students built robots/);
	await box.fill('Fifty students built robots.');
	await text.getByRole('button', { name: 'Save text' }).click();
	await expect(text.getByText('Corrected by a person.')).toBeVisible();
	await text.getByRole('button', { name: 'Back to the event' }).click();

	await details.getByRole('button', { name: 'Remove report.png' }).click();
	await page
		.getByRole('dialog', { name: 'Remove file' })
		.getByRole('button', { name: 'Remove file' })
		.click();
	await expect(details.getByText('Missing', { exact: true })).toHaveCount(4);
});

test('attendance asks for the number of participants', async ({ page }) => {
	const title = unique('Counted Event');
	await signIn(page, HOD);
	const { id } = await addEvent(page, title, -5);
	await page.goto(`/?event=${id}`);
	const details = page.getByRole('dialog', { name: title });
	await details.getByRole('button', { name: 'Add file: Attendance' }).click();
	const form = page.getByRole('dialog', { name: 'Add file' });
	await form.getByLabel('File', { exact: true }).setInputFiles({
		name: 'attendance.png',
		mimeType: 'image/png',
		buffer: await picture(page, 'Names of the students')
	});
	await form.getByRole('button', { name: 'Add file' }).click();
	const count = form.getByLabel('Number of participants');
	await expect(count).toBeFocused();
	await count.fill('42');
	await form.getByRole('button', { name: 'Add file' }).click();
	await expect(details.getByText('42 participants')).toBeVisible();
});

test('adding a profile asks for the resource person', async ({ page }) => {
	const title = unique('Guest Lecture');
	await signIn(page, HOD);
	const { id } = await addEvent(page, title, -5);
	await page.goto(`/?event=${id}`);
	const details = page.getByRole('dialog', { name: title });
	await details.getByRole('button', { name: 'Add file: Resource person profile' }).click();
	const upload = page.getByRole('dialog', { name: 'Add file' });
	await upload.getByLabel('File', { exact: true }).setInputFiles({
		name: 'profile.png',
		mimeType: 'image/png',
		buffer: await picture(page, 'Name: Asha Menon')
	});
	await upload.getByRole('button', { name: 'Add file' }).click();

	const form = page.getByRole('dialog', { name: 'Resource persons' });
	// The assistant's model suggests a name from the file, but a person decides.
	await expect(form.getByLabel('Name')).not.toHaveValue('', { timeout: 25_000 });
	await form.getByLabel('Name').fill('');
	await form.getByRole('button', { name: 'Confirm details' }).click();
	await expect(form.getByLabel('Name')).toBeFocused();
	await form.getByLabel('Name').fill('Asha Menon');
	await form.getByLabel('Type').selectOption('Industry');
	await form.getByLabel(/Designation/).fill('');
	await form.getByLabel(/Organisation/).fill('Example Cloud Ltd');
	await expect(form.getByLabel(/^Profile/)).toHaveValue(/\d+/);
	await form.getByRole('button', { name: 'Confirm details' }).click();
	await expect(details.getByText('Example Cloud Ltd', { exact: true })).toBeVisible();
	await expect(details.getByText('Not confirmed yet')).toHaveCount(0);

	await details.getByRole('button', { name: 'Change details' }).click();
	await form.getByRole('button', { name: 'Remove person 1' }).click();
	await form.getByRole('button', { name: 'Confirm details' }).click();
	await expect(details.getByText('None recorded')).toBeVisible();
});
