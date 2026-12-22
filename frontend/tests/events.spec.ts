import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { DIVYA, HOD, KARTHIK, addEvent, another, day, idOf, signIn, unique } from './helpers.ts';

test('an event goes from a proposal to an allocated team', async ({ page, browser }) => {
	const title = unique('Robotics Workshop');
	await signIn(page, KARTHIK);
	await page.getByRole('banner').getByRole('button', { name: 'Add event' }).click();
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

	const departments = form.getByRole('combobox', { name: 'Departments' });
	await expect(form.getByRole('button', { name: 'Remove CSE' })).toHaveCount(0);
	await departments.fill('ecx');
	await departments.press('Enter');
	await expect(form.getByRole('button', { name: 'Remove ECX' })).toBeVisible();
	await departments.press('Escape');

	const clubs = form.getByRole('combobox', { name: /Clubs/ });
	await clubs.click();
	await page.getByRole('option', { name: 'ISTE' }).click();
	await page.getByRole('option', { name: 'SCINTEL' }).click();
	await clubs.press('Escape');
	await expect(form, 'Esc closes only the list').toBeVisible();
	await form.getByRole('button', { name: 'Remove ISTE' }).click();
	await expect(form.getByRole('button', { name: 'Remove SCINTEL' })).toBeVisible();
	await expect(form.getByRole('button', { name: 'Remove ISTE' })).toHaveCount(0);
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
	const inCharge = review.getByLabel('In-charge');
	await expect(inCharge).toBeFocused();
	await expect(inCharge).toHaveAccessibleDescription('Choose the in-charge first.');
	await expect(inCharge.locator('optgroup').first()).toHaveAttribute('label', 'CSE');
	const divyaOption = inCharge.locator('option', { hasText: DIVYA });
	await inCharge.selectOption((await divyaOption.getAttribute('value'))!);
	const members = review.getByRole('combobox', { name: /Team members/ });
	await members.fill('karthik sub');
	await members.press('Enter');
	await expect(review.getByRole('button', { name: `Remove ${KARTHIK}` })).toBeVisible();
	// The in-charge is not offered again as a member.
	await members.fill('divya');
	await expect(hod.getByText('Nothing matches “divya”.')).toBeVisible();
	await members.press('Escape');
	await expect(review).toBeVisible();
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
	await expect(team.getByLabel('In-charge')).toHaveCount(0);
	await team.getByRole('combobox', { name: /Team members/ }).click();
	const cse = divya.getByRole('group', { name: 'CSE' });
	await cse.getByRole('option', { name: /Arun Prakash/ }).click();
	await expect(team.getByRole('button', { name: 'Remove Arun Prakash' })).toBeVisible();
	await team.getByRole('combobox', { name: /Team members/ }).press('Escape');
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

test('filters combine, and a copied link opens the same view', async ({ page }) => {
	await signIn(page, 'Anitha Selvam');
	await page.getByRole('button', { name: 'Filters' }).click();
	await page.getByLabel('Whose events').selectOption('All departments');
	await page.getByLabel('Academic year').selectOption('2025–26');
	await page.getByLabel('Club', { exact: true }).selectOption('KIOT AWS Academy');
	const past = page.getByRole('region', { name: /^Past/ });
	await expect(past.getByRole('heading', { level: 3 })).toHaveCount(2);
	await page.getByLabel('Faculty').selectOption(DIVYA);
	await expect(past.getByRole('heading', { level: 3 })).toHaveCount(1);
	await expect(page.getByRole('status').first()).toHaveText('1 event in 2025–26');

	const link = page.url();
	await page.goto('/');
	await page.goto(link);
	await page.getByRole('button', { name: /^Filters/ }).click();
	await expect(past.getByRole('heading', { level: 3 })).toHaveCount(1);
	await expect(page.getByLabel('Club', { exact: true })).toHaveValue('1');

	// Opening an event adds to the address, and Back closes it again.
	await past.getByRole('link', { name: 'Cloud Skills Workshop' }).click();
	const details = page.getByRole('dialog', { name: 'Cloud Skills Workshop' });
	await expect(details).toBeVisible();
	await expect(details.getByRole('button', { name: 'Edit' })).toHaveCount(0);
	await page.goBack();
	await expect(details).toBeHidden();
	expect(page.url()).toBe(link);

	await page.getByRole('button', { name: 'Clear' }).click();
	await expect(page).toHaveURL('/?scope=all');
});

test('the search in the top bar finds events and people', async ({ page, isMobile }) => {
	await signIn(page, 'Anitha Selvam', '/calendar?month=2026-11');
	const start = async () => {
		if (isMobile) await page.getByRole('button', { name: 'Search', exact: true }).click();
	};
	const search = page.getByRole('combobox', { name: 'Search events and people' });
	await start();
	await search.pressSequentially('mettur', { delay: 40 });
	await expect(page.getByRole('option')).toHaveCount(2);
	await expect(search).toBeFocused();
	await page.getByRole('option', { name: /Mettur/ }).click();
	const details = page.getByRole('dialog', { name: /Mettur/ });
	await expect(details).toBeVisible();
	await details.getByRole('button', { name: 'Close' }).click();
	await expect(page).toHaveURL('/calendar?month=2026-11');

	await start();
	await search.fill('divya');
	await expect(page.getByRole('option', { name: /Divya Natarajan/ })).toBeVisible();
	await search.press('ArrowDown');
	await search.press('Enter');
	await expect(page.getByRole('heading', { name: DIVYA, level: 1 })).toBeVisible();

	await start();
	await search.fill('mettur');
	await search.press('Enter');
	await expect(page.getByRole('heading', { name: 'Search results' })).toBeVisible();
	const past = page.getByRole('region', { name: /^Past/ });
	await expect(past.getByRole('listitem').filter({ has: page.getByRole('heading') })).toHaveCount(1);
	await page.getByRole('button', { name: 'Clear' }).click();
	await expect(page.getByRole('heading', { name: 'Your events' })).toBeVisible();
});

test('a click anywhere on an event opens it, and a name opens the person', async ({ page }) => {
	await signIn(page, HOD, '/?scope=all&year=2025&q=Cloud+Skills');
	const item = page.locator('li', { has: page.getByRole('link', { name: 'Cloud Skills Workshop' }) });
	await expect(item).not.toContainText('KIOT AWS Academy');
	await item.click();
	const details = page.getByRole('dialog', { name: 'Cloud Skills Workshop' });
	await expect(details).toContainText('KIOT AWS Academy');
	await details.getByRole('button', { name: 'Close' }).click();
	await item.getByRole('link', { name: DIVYA }).click();
	await expect(page).toHaveURL('/people/3');
	const leading = page.getByRole('region', { name: /^In-charge of/ });
	await expect(leading.getByRole('link', { name: 'Cloud Skills Workshop' })).toBeVisible();
	await expect(page.getByRole('region', { name: /^Team member of/ })).toBeVisible();
});

test('the action list stays closed after it is closed', async ({ page }) => {
	await signIn(page, HOD);
	const toggle = page.getByRole('button', { name: /^Needs your action/ });
	const review = page.getByRole('button', { name: 'Review Git and GitHub Basics' });
	await expect(review).toBeVisible();
	await toggle.click();
	await expect(review).toBeHidden();
	await page.reload();
	await expect(toggle).toHaveAttribute('aria-expanded', 'false');
	await expect(review).toBeHidden();
	await toggle.click();
	await expect(review).toBeVisible();
});

test('an HOD adds an event from a calendar day, already approved', async ({ page }) => {
	const title = unique('Added on a day');
	await signIn(page, HOD, '/calendar?month=2027-05');
	await page.getByRole('button', { name: /12 May 2027/ }).click();
	const chosen = page.getByRole('region', { name: 'Wednesday, 12 May 2027' });
	await chosen.getByRole('button', { name: 'Add event on this day' }).click();
	const form = page.getByRole('dialog', { name: 'Add event' });
	await expect(form.getByLabel('Start date')).toHaveValue('2027-05-12');
	await form.getByLabel('Title').fill(title);
	await form.getByRole('button', { name: 'Add event' }).click();
	const details = page.getByRole('dialog', { name: title });
	await expect(details).toContainText('Upcoming');
	await expect(details.getByRole('button', { name: 'Set in-charge' })).toBeVisible();
	await details.getByRole('button', { name: 'Close' }).click();
	await expect(chosen.getByRole('link', { name: title })).toBeVisible();
	await page.request.delete(`/api/events/${await idOf(page, title)}?version=1`);
});

test('the filters stay at the top while the list scrolls', async ({ page }) => {
	await signIn(page, HOD, '/?scope=all&year=all');
	await page.getByRole('region', { name: /^Past/ }).getByRole('heading', { level: 3 }).last().scrollIntoViewIfNeeded();
	const top = await page.locator('.toolbar').evaluate((bar) => bar.getBoundingClientRect().top);
	const bar = await page.getByRole('banner').evaluate((bar) => bar.getBoundingClientRect().bottom);
	expect(top).toBe(bar);
	expect(bar).toBeGreaterThan(50);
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
		await page.getByRole('main').getByRole('button', { name: 'Add event' }).click();
		await page.getByRole('combobox', { name: /Clubs/ }).click();
		await expect(page.getByRole('listbox')).toBeVisible();
		await check('add form');
		await page.goto('/calendar?month=2026-11&scope=all');
		await expect(page.getByRole('heading', { name: 'November 2026', exact: true })).toBeVisible();
		await check('calendar');
		await page.goto('/calendar?month=2026-11&day=2026-11-06');
		await expect(page.getByRole('heading', { name: 'Friday, 6 November 2026' })).toBeVisible();
		await check('calendar day');
		await page.goto('/people/3');
		await expect(page.getByRole('heading', { name: /In-charge of/ })).toBeVisible();
		await check('person');

		const { id } = await addEvent(page, unique('Accessible'), -3);
		await page.goto(`/?event=${id}`);
		await expect(page.getByRole('dialog')).toContainText('Missing');
		await check('details');
		await page.getByRole('button', { name: 'Set in-charge', exact: true }).click();
		await page.getByRole('combobox', { name: /Team members/ }).click();
		await expect(page.getByRole('listbox')).toBeVisible();
		await check('team');
		await page.goto(`/?event=${id}`);
		await page.getByRole('button', { name: 'Add file: Attendance' }).click();
		await check('upload');
		await page.goto(`/?event=${id}`);
		await page.getByRole('button', { name: 'Add details' }).click();
		await check('resource persons');
	});
}
