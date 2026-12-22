import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page } from '@playwright/test';

const icon = (page: Page, name: string) =>
	page.getByRole('button', { name, exact: true }).locator('svg');

const style = (locator: Locator, property: string) =>
	locator.evaluate((element, name) => getComputedStyle(element).getPropertyValue(name), property);

const background = (page: Page) => style(page.locator('body'), 'background-color');

const LIGHT = 'rgb(255, 255, 255)';
const DARK = 'rgb(15, 21, 48)';

let problems: string[];

test.beforeEach(({ page }) => {
	problems = [];
	page.on('pageerror', (error) => problems.push(error.message));
	page.on('console', (message) => {
		// Asking who is signed in answers 401 when nobody is, which the browser logs.
		const expected = message.location().url.endsWith('/api/auth/me');
		if (message.type() === 'error' && !expected) problems.push(message.text());
	});
});

test.afterEach(() => expect(problems, 'errors in the browser console').toEqual([]));

for (const scheme of ['light', 'dark'] as const) {
	test(`the ${scheme} theme passes the accessibility check`, async ({ page }) => {
		await page.emulateMedia({ colorScheme: scheme, reducedMotion: 'reduce' });
		await page.goto('/style-guide');
		expect(await background(page)).toBe(scheme === 'light' ? LIGHT : DARK);
		expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

		await page.getByRole('button', { name: 'Show a problem' }).click();
		await expect(page.getByText('could not be saved')).toBeVisible();
		await page.waitForTimeout(300);
		expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

		await page.getByRole('button', { name: 'Open a modal' }).click();
		await page.waitForTimeout(300);
		expect((await new AxeBuilder({ page }).include('dialog').analyze()).violations).toEqual([]);
	});
}

test('the theme follows the laptop until the person chooses', async ({ page }) => {
	await page.emulateMedia({ colorScheme: 'light' });
	await page.goto('/style-guide');
	await page.getByRole('button', { name: 'Switch to dark mode' }).click();
	expect(await background(page)).toBe(DARK);

	await page.reload({ waitUntil: 'commit' });
	await page.waitForSelector('meta[name="color-scheme"][content="dark"]', { state: 'attached' });
	await expect(page.getByRole('button', { name: 'Switch to light mode' })).toBeVisible();

	// Going back to the laptop's own setting follows the laptop again.
	await page.getByRole('button', { name: 'Switch to light mode' }).click();
	expect(await page.evaluate(() => localStorage.getItem('color-scheme'))).toBeNull();
	await page.emulateMedia({ colorScheme: 'dark' });
	await expect.poll(() => background(page)).toBe(DARK);
});

test('Nunito comes from the app itself', async ({ page }) => {
	const outside: string[] = [];
	page.on('request', (request) => {
		if (!request.url().startsWith('http://localhost') && !request.url().startsWith('data:')) {
			outside.push(request.url());
		}
	});
	await page.goto('/style-guide');
	await page.evaluate(() => document.fonts.ready);
	const loaded = await page.evaluate(() =>
		[...document.fonts].some((f) => f.family.includes('Nunito') && f.status === 'loaded')
	);
	expect(loaded).toBe(true);
	expect(outside).toEqual([]);
});

test('icons move on keyboard focus', async ({ page }) => {
	await page.goto('/style-guide');
	const add = page.getByRole('button', { name: 'Add event' });
	await page.getByRole('button', { name: /Switch to/ }).focus();
	await page.keyboard.press('Tab');
	await expect(add).toBeFocused();
	await expect.poll(() => style(icon(page, 'Add event'), 'rotate')).toBe('90deg');
	expect(await style(add, 'outline-width')).toBe('3px');
});

test('icons move on hover', async ({ page, isMobile }) => {
	test.skip(isMobile, 'Phones do not hover');
	await page.goto('/style-guide');
	const moves: [string, string, string][] = [
		['Add event', 'rotate', '90deg'],
		['Approve', 'scale', '1.15'],
		['Send back', 'translate', '-3px'],
		['Send again to HOD', 'translate', '3px'],
		['Edit', 'rotate', '-12deg'],
		['Add file', 'translate', '0px -3px'],
		['Download', 'translate', '0px 3px']
	];
	for (const [name, property, value] of moves) {
		await page.getByRole('button', { name, exact: true }).hover();
		await expect.poll(() => style(icon(page, name), property), name).toBe(value);
	}
	await page.getByRole('button', { name: 'Delete' }).hover();
	await expect.poll(() => style(icon(page, 'Delete').locator('.lid'), 'rotate')).toBe('-18deg');
});

test('nothing moves with reduced motion', async ({ page, isMobile }) => {
	test.skip(isMobile, 'Phones do not hover');
	await page.emulateMedia({ reducedMotion: 'reduce' });
	await page.goto('/style-guide');
	await page.getByRole('button', { name: 'Add event' }).hover();
	await page.waitForTimeout(300);
	expect(await style(icon(page, 'Add event'), 'rotate')).toBe('none');
	expect(await style(page.getByRole('button', { name: 'Add event' }), 'box-shadow')).not.toBe('none');
});

test('icon-only buttons show a tooltip', async ({ page, isMobile }) => {
	test.skip(isMobile, 'Phones do not hover');
	await page.goto('/style-guide');
	const button = page.getByRole('button', { name: 'Next month' });
	await button.hover();
	const tooltip = page.locator('.tooltip', { hasText: 'Next month' });
	const native = await button.evaluate((b) => b.hasAttribute('interestfor'));
	if (native) {
		await expect(tooltip).toBeVisible();
		const [a, b] = [(await button.boundingBox())!, (await tooltip.boundingBox())!];
		expect(Math.abs(a.x + a.width / 2 - (b.x + b.width / 2))).toBeLessThan(4);
	} else await expect(button).toHaveAttribute('title', 'Next month');
});

test('a second press is ignored while saving', async ({ page }) => {
	await page.goto('/style-guide');
	const save = page.getByRole('button', { name: 'Save changes' });
	await save.click();
	const working = page.getByRole('button', { name: 'Saving' });
	await expect(working).toHaveAttribute('aria-disabled', 'true');
	await expect(page.getByRole('button', { name: 'Saved' })).toBeVisible();
	await expect(save).toBeVisible();
});

test('the modal opens, closes and returns focus', async ({ page, isMobile }) => {
	await page.goto('/style-guide');
	const opener = page.getByRole('button', { name: 'Open a modal' });
	const modal = page.getByRole('dialog', { name: 'Robotics Hands-on Workshop' });

	await opener.click();
	await expect(modal).toBeVisible();
	await expect(modal.getByRole('heading', { level: 1 })).toBeFocused();
	if (isMobile) {
		const view = page.viewportSize()!;
		await expect
			.poll(async () => {
				const box = (await modal.boundingBox())!;
				return [box.x, box.width, Math.round(box.y + box.height)];
			})
			.toEqual([0, view.width, view.height]);
	}
	await page.keyboard.press('Escape');
	await expect(modal).toBeHidden();
	await expect(opener).toBeFocused();

	await opener.click();
	await modal.getByRole('button', { name: 'Close' }).click();
	await expect(modal).toBeHidden();

	await opener.click();
	await page.mouse.click(5, 5);
	await expect(modal).toBeHidden();
});

test('messages wait for a modal and can be closed', async ({ page }) => {
	await page.goto('/style-guide');
	await page.getByRole('button', { name: 'Open a modal' }).click();
	await page.getByRole('dialog').getByRole('button', { name: 'Approve' }).click();
	const region = page.getByRole('region', { name: 'Notifications' });
	await expect(region.getByText('Event approved')).toBeVisible();

	await page.getByRole('button', { name: 'Show a problem' }).click();
	await expect(region.getByText('could not be saved')).toBeVisible();
	await region.getByRole('button', { name: 'Close message' }).last().click();
	await expect(region.getByText('could not be saved')).toBeHidden();
	await region.getByRole('button', { name: 'Close message' }).click();
	await expect(region).toBeHidden();
});

test('nothing runs off the side of the screen', async ({ page }) => {
	for (const path of ['/sign-in', '/style-guide']) {
		await page.goto(path);
		const extra = await page.evaluate(
			() => document.documentElement.scrollWidth - document.documentElement.clientWidth
		);
		expect(extra, path).toBe(0);
	}
});
