// Writes src/lib/api-types.ts from the back end's own contract, so the two cannot disagree.
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import openapiTS, { astToString } from 'openapi-typescript';

const python =
	process.env.APP_PYTHON ??
	(process.platform === 'win32' ? '..\\.venv\\Scripts\\python' : '../.venv/bin/python');

const contract = execFileSync(python, ['-m', 'app.openapi'], {
	cwd: '../backend',
	encoding: 'utf8'
});
const types = astToString(await openapiTS(JSON.parse(contract)));
writeFileSync(
	'src/lib/api-types.ts',
	`// Made by \`npm run api-types\`. Do not edit by hand.\n\n${types}`
);
