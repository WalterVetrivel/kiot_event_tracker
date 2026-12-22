import type { ActivityEntry, CalendarEvent, Report, DocumentInfo, EventDetails, EventInfo, FileType } from './api.ts';
import { dateRange, today } from './dates.ts';

export const FILE_TYPES: Record<FileType, string> = {
	circular: 'Circular',
	profile: 'Resource person profile',
	attendance: 'Attendance',
	report: 'Report',
	other: 'Other files'
};

export const NEEDED = ['circular', 'profile', 'attendance', 'report'] as const;

export const PERSON_TYPES = {
	industry: 'Industry',
	academic: 'Academic',
	government: 'Government',
	other: 'Other'
} as const;

/** Why a report could not check an event. */
export const WHY_NOT: Record<NonNullable<Report['result']>['not_checked'][number]['reason'], string> = {
	no_profile: 'No resource person profile',
	not_confirmed: 'Resource person details not confirmed',
	no_files: 'No files to read',
	not_quoted: 'The assistant found no exact words to support its answer',
	ai_limit: 'The assistant’s limit was reached',
	ai_failed: 'The assistant could not check this one'
};

export const missingFiles = (event: EventInfo) =>
	NEEDED.filter((type) => event.files[type] === 'missing');

export const list = (words: string[]) =>
	new Intl.ListFormat('en-GB', { type: 'conjunction' }).format(words);

export const lowerFirst = (text: string) => text.charAt(0).toLowerCase() + text.slice(1);

/** Where the event has got to. */
export function eventState(event: EventInfo) {
	if (event.state === 'pending') return 'Waiting for approval';
	if (event.state === 'returned') return 'Sent back';
	if (event.when === 'past') return 'Completed';
	return event.start_date <= today().toString() ? 'On now' : 'Upcoming';
}

/** The colour of an event, the same as in the calendar. */
export function eventKind(event: EventInfo): CalendarEvent['kind'] {
	if (event.state !== 'approved') return 'waiting';
	if (event.when === 'upcoming') return 'upcoming';
	return missingFiles(event).length ? 'missing' : 'complete';
}

export function readingState(document: DocumentInfo): string {
	switch (document.index_status) {
		case 'queued':
			return 'Waiting to be read';
		case 'reading':
			return 'Reading the text';
		case 'check_text':
			return 'Check text';
		case 'failed':
			return document.index_error ?? 'The text could not be read.';
		default:
			return 'Text read';
	}
}

export function fileSize(bytes: number): string {
	const kilobytes = bytes / 1024;
	return kilobytes < 1000
		? `${Math.max(1, Math.round(kilobytes))} KB`
		: `${(kilobytes / 1024).toFixed(1)} MB`;
}

export function whoApproves(event: EventDetails): string {
	const hod = event.hod ? `${event.hod.name}, HOD of ${event.host_department.name},` : 'The HOD';
	return `Added by ${event.created_by.name}. ${hod} approves it and chooses the in-charge.`;
}

const DETAILS: Record<string, string> = {
	title: 'Title',
	start_date: 'Start date',
	end_date: 'End date',
	departments: 'Departments',
	clubs: 'Clubs',
	category: 'Category',
	venue: 'Venue'
};

function inWords(value: unknown): string {
	if (Array.isArray(value)) return value.length ? value.join(', ') : 'none';
	if (value === null || value === undefined || value === '') return 'not set';
	const text = String(value);
	return /^\d{4}-\d\d-\d\d$/.test(text) ? dateRange(text, text) : text;
}

/** What happened, and any details worth showing under it. */
export function activity(entry: ActivityEntry): { what: string; details: string[] } {
	const after = entry.after ?? {};
	const before = entry.before ?? {};
	const fileType = (value: unknown) =>
		lowerFirst(FILE_TYPES[value as FileType] ?? 'file').replace('other files', 'other file');
	switch (entry.action) {
		case 'created':
			return { what: 'Added the event', details: [] };
		case 'updated':
			return {
				what: 'Changed the details',
				details: Object.keys(after).map(
					(name) =>
						`${DETAILS[name] ?? name}: ${inWords(before[name])} changed to ${inWords(after[name])}`
				)
			};
		case 'approved':
			return { what: 'Approved the event', details: [] };
		case 'returned':
			return { what: 'Sent the event back', details: [inWords(after.reason)] };
		case 'resubmitted':
			return { what: 'Sent the event to the HOD again', details: [] };
		case 'team_changed':
			return {
				what: 'Changed the team',
				details: [`In-charge: ${inWords(after.in_charge)}`, `Members: ${inWords(after.members ?? [])}`]
			};
		case 'deleted':
			return { what: 'Deleted the event', details: [] };
		case 'restored':
			return { what: 'Restored the event', details: [] };
		case 'file_added':
			return { what: `Added a file: ${fileType(after.type)}`, details: [inWords(after.name)] };
		case 'file_removed':
			return { what: `Removed a file: ${fileType(before.type)}`, details: [inWords(before.name)] };
		case 'text_corrected':
			return {
				what: 'Corrected the text of a file',
				details: [`${inWords(after.name)}, page ${after.page}`]
			};
		case 'resource_persons_confirmed':
			return { what: 'Confirmed the resource persons', details: (after.people as string[]) ?? [] };
	}
	return { what: entry.action, details: [] };
}
