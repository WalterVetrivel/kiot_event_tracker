/** The address with some of its details changed. A null value removes that detail. */
export function withQuery(url: { pathname: string; searchParams: { toString(): string } }, changes: Record<string, string | number | null>): string {
	const query = new URLSearchParams(url.searchParams.toString());
	for (const [name, value] of Object.entries(changes)) {
		if (value === null || value === '') query.delete(name);
		else query.set(name, String(value));
	}
	const text = query.toString();
	return text ? `${url.pathname}?${text}` : url.pathname;
}
