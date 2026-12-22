// Plays Groq and Ollama for the browser tests, so they need no key, no model and no internet.
// It answers by simple rules, but talks exactly like the real ones.
import { createServer } from 'node:http';

const LOCAL = 'small-model:4b';

interface Message {
	role: string;
	content: string;
}

/** What to say, or which tool to call, for one request. */
function decide(messages: Message[]) {
	const system = messages[0]?.content ?? '';
	const asked = messages.findLast((each) => each.role === 'user')?.content ?? '';
	const last = messages.at(-1)!;

	if (system.includes('meet a condition')) {
		const passages = asked.split(/\n\n(?=Passage \d)/).slice(1);
		const found = passages.findIndex((each) => each.includes('longer session'));
		const quote = /[^.\n]*longer session[^.\n]*/.exec(passages[found] ?? '')?.[0].trim();
		return JSON.stringify({ meets: found >= 0, passage: found < 0 ? null : found + 1, quote });
	}
	if (system.includes('resource persons that this profile describes')) {
		const [name = '', designation = '', organisation = ''] = asked.split('\n').filter(Boolean);
		return JSON.stringify({ people: [{ name, designation, organisation, type: 'industry' }] });
	}

	if (last.role === 'tool') {
		if (last.content.includes('waiting_for_approval')) return 'Please check this change.';
		if (last.content.includes('shown_to_the_person')) return 'The report is ready to open.';
		const found = /"source":\s*(\d+)/.exec(last.content)?.[1];
		return found
			? `Here is what I found:\n\n- **It was useful.** Participants liked it [${found}]\n- <b>Not HTML</b>`
			: `I could not find that. ${last.content.slice(0, 200)}`;
	}

	const event_id = Number(/event (\d+)/i.exec(asked)?.[1]);
	const named = /“(.+?)”/.exec(asked)?.[1];
	const staged = /f_[0-9a-f]+/.exec(asked)?.[0];
	if (staged) return { name: 'upload_document', arguments: { staged_file_id: staged, event_id, type: 'circular' } };
	if (/venue/i.test(asked)) return { name: 'update_event', arguments: { event_id, venue: named } };
	if (/delete/i.test(asked)) return { name: 'delete_event', arguments: { event_id } };
	if (/add an event/i.test(asked)) {
		return {
			name: 'create_event',
			arguments: { title: named, start_date: '2027-03-10', venue: 'Seminar Hall' }
		};
	}
	if (/industry/i.test(asked)) {
		return {
			name: 'build_report',
			arguments: { question: asked, resource_person_type: 'industry', when: 'past' }
		};
	}
	return { name: 'search_documents', arguments: { query: asked } };
}

const words = (text: string) => text.split(/(?<= )/);
const pause = (time: number) => new Promise((done) => setTimeout(done, time));

createServer(async (request, response) => {
	let text = '';
	for await (const part of request) text += part;
	const body = text ? JSON.parse(text) : {};
	const json = (value: unknown, status = 200, headers: Record<string, string> = {}) => {
		response.writeHead(status, { 'content-type': 'application/json', ...headers });
		response.end(JSON.stringify(value));
	};

	if (request.url === '/api/tags') {
		return json({ models: [{ model: LOCAL, name: LOCAL, size: 3_000_000_000 }] });
	}
	if (request.url === '/api/show') return json({ capabilities: ['completion', 'tools'], model_info: {} });

	if (request.url !== '/api/chat' && !request.url?.endsWith('/chat/completions')) {
		return json({ status: 'ready' });
	}
	const local = request.url === '/api/chat';
	const asked = body.messages.findLast((each: Message) => each.role === 'user').content;
	if (!local && /at the limit/.test(asked)) {
		return json({ error: { message: 'Limit reached' } }, 429, { 'retry-after': '600' });
	}
	const reply = decide(body.messages);
	const send = (value: unknown) =>
		response.write(local ? `${JSON.stringify(value)}\n` : `data: ${JSON.stringify(value)}\n\n`);
	const part = (message: object, done = false) =>
		send(
			local
				? { model: body.model, message: { role: 'assistant', content: '', ...message }, done }
				: {
						id: 'x',
						object: 'chat.completion.chunk',
						created: 1,
						model: body.model,
						choices: [{ index: 0, delta: message, finish_reason: done ? 'stop' : null }]
					}
		);
	response.writeHead(200, { 'content-type': local ? 'application/x-ndjson' : 'text/event-stream' });
	if (/take your time/.test(asked)) await pause(20_000);
	if (typeof reply === 'string') {
		for (const word of words(reply)) {
			part({ content: word });
			await pause(10);
		}
	} else if (local) {
		part({ tool_calls: [{ function: reply }] });
	} else {
		const call = { name: reply.name, arguments: JSON.stringify(reply.arguments) };
		part({ tool_calls: [{ index: 0, id: 'call_1', type: 'function', function: call }] });
	}
	part({}, true);
	if (!local) response.write('data: [DONE]\n\n');
	response.end();
}).listen(Number(process.env.PORT), '127.0.0.1');
