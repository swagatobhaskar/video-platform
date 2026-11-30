export const ssr = false;   // render in the browser

/**
 * The reason for ssr = false: the refresh cookie is only sent to /api/auth/..., never to page URLs.
 * The SvelteKit server therefore can't refresh an expired session during page rendering,
 * so doing the auth work in the browser is simpler and more reliable.
*/