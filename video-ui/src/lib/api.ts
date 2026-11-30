// A fetch wrapper

import { user } from "./user";

const SAFE = [ 'GET', 'HEAD', 'OPTIONS' ];

export function getCookie(name: string): string | null {
    const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
    return match ? decodeURIComponent(match[1]) : null;
}

// If several requests fail at once, they all share ONE refresh call
let refreshing: Promise<boolean> | null = null;

/**
 * 
 * Why the shared refreshing variable matters: refresh tokens are single-use now.
 * If five requests each refreshed on their own, the second one would look like token theft and kill the session.
 */

function refresh(): Promise<boolean> {
    refreshing ??= fetch(`/api/auth/refresh-token`, {
        method: 'POST',
        headers: { 'X-CSRF-Token': getCookie('csrf_token') ?? '' }
    })
        .then((r) => r.ok)
        .catch(() => false)
        .finally(() => (refreshing = null));
    return refreshing;
}

export async function apiFetch(url: string, init: RequestInit = {}, retry = true): Promise<Response> {
    const method = (init.method ?? 'GET').toUpperCase();
    const headers = new Headers(init.headers);

    if (!SAFE.includes(method)) {
        headers.set('X-CSRF-Token', getCookie('csrf_token') ?? '');
    }

    const res = await fetch(url, { ...init, method, headers});

    // 401 on a normal endpoint: refresh once, retry once
    if (res.status === 401 && retry && !url.startsWith('/api/auth/')) {
        if (await refresh()) return apiFetch(url, init, false);
        user.set(null);  // refresh failed: the session is really over
    }

    return res;
}
