import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			// One page for every address. FastAPI serves it, so no Node server runs.
			adapter: adapter({ fallback: '200.html' })
		})
	],
	server: {
		// Keeps the browser's own Host header, which the back end compares with Origin.
		proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false } }
	}
});
