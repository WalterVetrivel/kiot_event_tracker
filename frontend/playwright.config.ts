import { defineConfig, devices } from '@playwright/test';

const PORT = '8765';
const python =
	process.env.APP_PYTHON ??
	(process.platform === 'win32' ? '..\\.venv\\Scripts\\python' : '../.venv/bin/python');

// Runs the real app on a separate port with its own data folder.
// Build the front end first with `npm run build`.
export default defineConfig({
	testDir: 'tests',
	outputDir: 'test-results',
	forbidOnly: !!process.env.CI,
	reporter: 'list',
	use: {
		baseURL: `http://localhost:${PORT}`,
		launchOptions: { executablePath: process.env.CHROMIUM_PATH },
		screenshot: 'only-on-failure'
	},
	projects: [
		{ name: 'desktop', use: { ...devices['Desktop Chrome'] } },
		{ name: 'phone', use: { ...devices['Pixel 7'], viewport: { width: 360, height: 740 } } }
	],
	webServer: {
		command: `"${python}" -m app`,
		cwd: '../backend',
		url: `http://127.0.0.1:${PORT}/api/health`,
		env: { PORT, DATA_DIR: 'data/browser-tests' }
	}
});
