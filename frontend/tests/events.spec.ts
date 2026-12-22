import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { DIVYA, HOD, KARTHIK, addEvent, another, day, signIn, unique } from './helpers.ts';

test('an event goes from a proposal to an allocated team', async ({ page, browser }) => {
	const title = unique('Robotics Workshop');
	await signIn(page, KARTHIK);
	await page.getByRole('button', { name: 'Add event' }).click();
	const form = page.getByRole('dialog', { name: 'Add event' });

	// Mistakes are shown beside the field, and focus goes to the first.
	await form.getByRole('button', { name: 'Send for approval' }).click();
	await expect(form.getByLabel('Title')).toBeFocused();
	await expect(form.getByLabel('Title')).toHaveAccessibleDescription(/at least 3/);
	await form.getByLabel('Title').fill(title);
	await expect(form.getByText('at least 3')).toHaveCount(0);

	await form.getByLabel('Start date').fill(day(20));
	await form.getByLabel(/End date/).fill(day(19));
	await form.getByRole('button', { name: 'Send for approval' }).click();
	await expect(form.getByText('on or after the start date')).toBeVisible();
	await form.getByLabel(/End date/).fill(day(21));

	await expect(form.getByRole('checkbox', { name: /CSE/ })).toBeDisabled();
	await form.getByRole('checkbox', { name: 'ECX' }).check();
	await form.getByLabel('New club').fill('scintel');
	await form.getByLabel('New club').press('Enter');
	await expect(form.getByRole('checkbox', { name: 'SCINTEL' })).toBeChecked();
	const club = unique('Club');
	await form.getByLabel('New club').fill(club);
	await form.getByRole('button', { name: 'Add to list' }).last().click();
	await expect(form.getByRole('checkbox', { name: club })).toBeChecked();
	await form.getByRole('button', { name: 'Send for approval' }).click();

	await expect(form).toBeHidden();
	await expect(page.getByText('Event sent to your HOD.')).toBeVisible();
	const sent = page.getByRole('region', { name: /Sent to your HOD/ });
	await expect(sent.getByRole('link', { name: title })).toBeVisible();

	const hod = await another(browser, page, HOD);
	const queue = hod.getByRole('region', { name: /Needs your action/ });
	await queue.getByRole('button', { name: `Review ${title}` }).click();
	const review = hod.getByRole('dialog', { name: 'Review event' });
	await review.getByRole('button', { name: 'Approve and allocate' }).click();
	await expect(review.getByText('Choose the in-charge first.')).toBeFocused();
	await review.getByRole('radio', { name: `${DIVYA} as in-charge` }).check();
	await review.getByRole('checkbox', { name: `${KARTHIK} as member` }).check();
	await review.getByRole('button', { name: 'Approve and allocate' }).click();
	const details = hod.getByRole('dialog', { name: title });
	await expect(details.getByText('In-charge', { exact: true })).toBeVisible();
	await details.getByRole('button', { name: 'Close' }).click();
	await expect(queue.getByRole('link', { name: title })).toHaveCount(0);
	await hod.context().close();

	// The in-charge chooses members, and cannot choose another in-charge.
	const divya = await another(browser, page, DIVYA, `/?year=all&q=${encodeURIComponent(title)}`);
	await divya.getByRole('link', { name: title }).click();
	await divya.getByRole('button', { name: 'Choose members' }).click();
	const team = divya.getByRole('dialog', { name: 'Choose the team' });
	await expect(team.getByRole('checkbox', { name: 'Arun Prakash as member' })).toBeVisible();
	await expect(team.getByRole('radio')).toHaveCount(0);
	await team.getByRole('checkbox', { name: 'Arun Prakash as member' }).check();
	await team.getByRole('button', { name: 'Save team' }).click();
	const after = divya.getByRole('dialog', { name: title });
	await expect(after.getByText('Arun Prakash').first()).toBeVisible();
	await after.getByText(/^Activity/).click();
	await expect(after.getByText('Changed the team').first()).toBeVisible();
	await divya.context().close();
});

test('an event is sent back, changed and sent again', async ({ page, browser }) => {
	const title = unique('Coding Marathon');
	await signIn(page, KARTHIK);
	const { id } = await addEvent(page, title, 15);
	const hod = await another(browser, page, HOD, `/?event=${id}`);
	await hod.getByRole('button', { name: 'Review', exact: true }).click();
	await hod.getByRole('button', { name: 'Send back' }).click();
	const reason = hod.getByRole('dialog', { name: 'Send back' });
	await reason.getByRole('button', { name: 'Send back' }).click();
	await expect(reason.getByRole('textbox')).toBeFocused();
	await reason.getByRole('textbox').fill('This clashes with the tests.');
	await reason.getByRole('button', { name: 'Send back' }).click();
	await expect(hod.getByRole('dialog', { name: title })).toContainText('Sent back by the HOD');

	await page.reload();
	await expect(page.getByText('This clashes with the tests.').first()).toBeVisible();
	await page.getByRole('button', { name: `Edit and send again ${title}` }).click();
	const form = page.getByRole('dialog', { name: 'Edit event' });
	await form.getByLabel('Start date').fill(day(25));
	await form.getByLabel(/End date/).fill(day(25));
	await form.getByRole('button', { name: 'Send again to HOD' }).click();
	const details = page.getByRole('dialog', { name: title });
	await expect(details).toContainText('Waiting for approval');

	await details.getByRole('button', { name: 'Withdraw' }).click();
	await page
		.getByRole('dialog', { name: 'Withdraw event' })
		.getByRole('button', { name: 'Withdraw' })
		.click();
	await expect(page.getByRole('dialog')).toHaveCount(0);
	await expect(page.getByRole('link', { name: title })).toHaveCount(0);
	await hod.context().close();
});

test('two people edit one event and nothing typed is lost', async ({ page }) => {
	const title = unique('Shared Event');
	await signIn(page, HOD);
	const { id } = await addEvent(page, title, 10);
	await page.goto(`/?event=${id}`);
	await page.getByRole('button', { name: 'Edit', exact: true }).click();
	const form = page.getByRole('dialog', { name: 'Edit event' });
	await form.getByLabel(/Venue/).fill('Main Auditorium');

	const other = await page.request.patch(`/api/events/${id}`, {
		data: { version: 1, title: `${title} moved`, category_id: 1 }
	});
	expect(other.ok()).toBe(true);

	await form.getByRole('button', { name: 'Save changes' }).click();
	await expect(form.getByRole('alert')).toContainText('Someone else changed this event');
	await form.getByRole('button', { name: 'Load the latest event' }).click();
	await expect(form.getByLabel('Title')).toHaveValue(`${title} moved`);
	await expect(form.getByLabel(/Venue/)).toHaveValue('Main Auditorium');
	await form.getByRole('button', { name: 'Save changes' }).click();
	const details = page.getByRole('dialog', { name: `${title} moved` });
	await expect(details).toContainText('Main Auditorium');
	await expect(details).toContainText('Workshop');
});

test('a deleted event can be restored', async ({ page }) => {
	const title = unique('Deleted Event');
	await signIn(page, HOD);
	const { id } = await addEvent(page, title, 10);
	await page.goto(`/?event=${id}`);
	await page.getByRole('button', { name: 'Delete', exact: true }).click();
	await page
		.getByRole('dialog', { name: 'Delete event' })
		.getByRole('button', { name: 'Delete' })
		.click();
	await expect(page.getByRole('dialog')).toHaveCount(0);

	await page.getByRole('button', { name: 'Deleted events' }).click();
	await page.getByRole('link', { name: title }).click();
	const details = page.getByRole('dialog', { name: title });
	await details.getByRole('button', { name: 'Restore event' }).click();
	await expect(details.getByRole('button', { name: 'Edit' })).toBeVisible();
});

test('filters combine, and a copied link opens the same view', async ({ page, isMobile }) => {
	await signIn(page, 'Anitha Selvam');
	if (isMobile) await page.getByRole('button', { name: 'Filters' }).click();
	await page.getByLabel('Whose events').selectOption('All departments');
	await page.getByLabel('Academic year').selectOption('2025–26');
	await page.getByLabel('Club', { exact: true }).selectOption('KIOT AWS Academy');
	const past = page.getByRole('region', { name: /^Past/ });
	await expect(past.getByRole('listitem')).toHaveCount(2);
	await page.getByLabel('Faculty').selectOption(DIVYA);
	await expect(past.getByRole('listitem')).toHaveCount(1);
	await expect(page.getByRole('status').first()).toHaveText('1 event in 2025–26');

	const link = page.url();
	await page.goto('/');
	await page.goto(link);
	await expect(past.getByRole('listitem')).toHaveCount(1);
	await expect(page.getByLabel('Club', { exact: true })).toHaveValue('1');

	// Opening an event adds to the address, and Back closes it again.
	await past.getByRole('link', { name: 'Cloud Skills Workshop' }).click();
	const details = page.getByRole('dialog', { name: 'Cloud Skills Workshop' });
	await expect(details).toBeVisible();
	await expect(details.getByRole('button', { name: 'Edit' })).toHaveCount(0);
	await page.goBack();
	await expect(details).toBeHidden();
	expect(page.url()).toBe(link);

	await page.getByRole('button', { name: 'Clear filters' }).click();
	await expect(page).toHaveURL('/?scope=all');
});

test('search waits for a pause and keeps the focus', async ({ page }) => {
	await signIn(page, 'Anitha Selvam', '/?scope=all&year=all');
	const past = page.getByRole('region', { name: /^Past/ });
	const search = page.getByRole('searchbox', { name: 'Search' });
	await search.pressSequentially('mettur', { delay: 40 });
	await expect(past.getByRole('listitem')).toHaveCount(1);
	await expect(search).toBeFocused();
	await expect(search).toHaveValue('mettur');
	await search.fill('nothing like this');
	await expect(past).toContainText('No past events match these filters.');
});

test('the filters stay at the top while the list scrolls', async ({ page }) => {
	await signIn(page, HOD, '/?scope=all&year=all');
	await page.getByRole('region', { name: /^Past/ }).getByRole('listitem').last().scrollIntoViewIfNeeded();
	const top = await page.locator('.toolbar').evaluate((bar) => bar.getBoundingClientRect().top);
	expect(top).toBe(0);
});

test('an address with an unknown event explains itself', async ({ page }) => {
	await signIn(page, KARTHIK, '/?event=999999');
	const modal = page.getByRole('dialog', { name: 'Event not found' });
	await modal.getByRole('button', { name: 'Close' }).click();
	await expect(modal).toBeHidden();
	await expect(page).toHaveURL('/');
});

test('the calendar shows an event across weeks and months', async ({ page, isMobile }) => {
	await signIn(page, HOD);
	const title = unique('Long Course');
	// Friday 29 January to Tuesday 2 February 2027
	await page.request.post('/api/events', {
		data: { title, start_date: '2027-01-29', end_date: '2027-02-02', department_ids: [1] }
	});
	await page.goto('/calendar?month=2027-01');
	const bars = page.locator('.month a', { hasText: title });
	await expect(bars).toHaveCount(1);
	await expect(bars).toHaveCSS('grid-column-start', '5');
	await expect(bars).toHaveCSS('grid-column-end', 'span 3');

	await page.getByRole('button', { name: 'Next month' }).click();
	await expect(page.getByRole('heading', { name: 'February 2027', exact: true })).toBeVisible();
	await expect(bars).toHaveCSS('grid-column-start', '1');
	await expect(bars).toHaveCSS('grid-column-end', 'span 2');
	await expect(page).toHaveURL('/calendar?month=2027-02');

	await page.getByRole('link', { name: /^Nov 2026/ }).click();
	const fdp = page.locator('.month').getByRole('link', { name: /Research Paper Writing FDP/ });
	await expect(fdp).toHaveCSS('grid-column-end', 'span 5');
	await expect(page.getByRole('heading', { name: 'Events in November 2026' })).toBeVisible({
		visible: isMobile
	});
	await fdp.click();
	await expect(page.getByRole('dialog', { name: 'Research Paper Writing FDP' })).toBeVisible();
	await page.goBack();

	await page.getByRole('link', { name: 'All departments' }).click();
	await expect(page.locator('.month').getByRole('link', { name: /Bridge Design/ })).toBeVisible();
});

for (const colorScheme of ['light', 'dark'] as const) {
	test(`event screens are accessible in the ${colorScheme} theme`, async ({ page }) => {
		test.slow();
		await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
		await signIn(page, HOD);
		const check = async (name: string) => {
			await page.waitForTimeout(250);
			const { violations } = await new AxeBuilder({ page }).analyze();
			expect(violations, name).toEqual([]);
			const extra = await page.evaluate(
				() => document.documentElement.scrollWidth - document.documentElement.clientWidth
			);
			expect(extra, `${name} fits the width`).toBe(0);
		};
		await page.goto('/?scope=all&year=all');
		await check('home');
		await page.getByRole('button', { name: 'Add event' }).click();
		await check('add form');
		await page.goto('/calendar?month=2026-11&scope=all');
		await expect(page.getByRole('heading', { name: 'November 2026', exact: true })).toBeVisible();
		await check('calendar');

		const { id } = await addEvent(page, unique('Accessible'), -3);
		await page.goto(`/?event=${id}`);
		await expect(page.getByRole('dialog')).toContainText('Missing');
		await check('details');
		await page.getByRole('button', { name: 'Set in-charge', exact: true }).click();
		await expect(page.getByRole('radio').first()).toBeVisible();
		await check('team');
		await page.goto(`/?event=${id}`);
		await page.getByRole('button', { name: 'Add file: Attendance' }).click();
		await check('upload');
		await page.goto(`/?event=${id}`);
		await page.getByRole('button', { name: 'Add details' }).click();
		await check('resource persons');
	});
}
