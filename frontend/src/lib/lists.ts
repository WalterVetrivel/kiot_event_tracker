import type { Category, Choice, Department, Faculty } from './api.ts';

/** What the forms and filters offer to choose from. */
export interface Lists {
	departments: Department[];
	clubs: Choice[];
	categories: Category[];
	faculty: Faculty[];
	years: number[];
}
