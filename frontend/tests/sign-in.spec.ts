import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

test('choosing a person, then switching to another', async ({ page }) => {
	await page.goto('/');
	await expect(page).toHaveURL('/sign-in');
	await expect(page.getByRole('region')).toHaveCount(9);

	const cse = page.getByRole('region', { name: /^CSE/ });
	await expect(cse.getByRole('button').first()).toHaveText(/Mr\. T\. Karthikeyan\s*HOD/);
	await cse.getByRole('button', { name: 'Karthik Subramani' }).click();
	await expect(page).toHaveURL('/');
	await expect(page.getByRole('heading', { name: 'Welcome, Karthik Subramani' })).toBeVisible();
	await expect(page.getByRole('banner')).toContainText('Faculty, CSE');

	await page.reload();
	await expect(page.getByRole('banner')).toContainText('Karthik Subramani');

	await page.getByRole('button', { name: 'Switch person' }).click();
	await expect(page).toHaveURL('/sign-in');
	await page.getByRole('button', { name: /Karthikeyan/ }).click();
	await expect(page.getByRole('banner')).toContainText('HOD, CSE');
});

test('signing in returns to the page that was asked for', async ({ page }) => {
	await page.goto('/?club=4');
	await expect(page).toHaveURL('/sign-in?next=%2F%3Fclub%3D4');
	await page.getByRole('button', { name: 'Divya Natarajan' }).click();
	await expect(page).toHaveURL('/?club=4');
});

test('signing in never leads to another website', async ({ page }) => {
	for (const next of ['https://example.com/', '//example.com', '/\\example.com']) {
		await page.goto(`/sign-in?next=${encodeURIComponent(next)}`);
		await page.getByRole('button', { name: 'Divya Natarajan' }).click();
		await expect(page).toHaveURL('/');
	}
});

test('a stopped server is explained', async ({ page }) => {
	await page.route('**/api/**', (route) => route.abort());
	await page.goto('/sign-in');
	await expect(page.getByRole('alert').first()).toContainText('not answering');
	await page.unroute('**/api/**');
	await page.getByRole('button', { name: 'Try again' }).click();
	await expect(page.getByRole('button', { name: /Karthikeyan/ })).toBeVisible();
	await expect(page.getByRole('alert')).toHaveCount(0);
});

for (const colorScheme of ['light', 'dark'] as const) {
	test(`sign-in and header are accessible in the ${colorScheme} theme`, async ({ page }) => {
		await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
		await page.goto('/sign-in');
		await expect(page.getByRole('button', { name: /Karthikeyan/ })).toBeVisible();
		expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

		await page.getByRole('button', { name: /Karthikeyan/ }).click();
		await expect(page.getByRole('heading', { name: /Welcome/ })).toBeVisible();
		expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
		const extra = await page.evaluate(
			() => document.documentElement.scrollWidth - document.documentElement.clientWidth
		);
		expect(extra).toBe(0);
	});
}
