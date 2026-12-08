import { error, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { apiFetch } from '$lib/api';
import type { PageLoad } from './$types';
import type { User } from '$lib/types/User';

export const load: PageLoad = async ({ depends }) => {
    depends('app:users'); // lets you call invalidate('app:users') to reload after changes

    const response = await apiFetch('/api/user/all');

    // 401 here means the refresh also failed, so the session is really over
    if (response.status === 401) redirect(303, resolve("/auth/login"));
    if (response.status === 403) error(403, "You are not authorized");
    if (!response.ok) error(response.status, 'Unable to fetch users');

    const data = await response.json();
	const users: User[] = Array.isArray(data) ? data : data.users;

    if (!Array.isArray(users)) error(502, 'Invalid users response');

    return { users };
}



// import { error } from '@sveltejs/kit';
// import type { PageServerLoad } from './$types';

// import type { User } from '$lib/types/User';

// export const load: PageServerLoad = async ({ fetch }) => {
//     try {
//         const response = await fetch('/api/user/all', {
//             headers: {
//                 "Accept": 'application/json',
//                 "Content-Type": 'application/json'
//                 // Add your backend authentication headers here.
//             }
//         });

//         if (!response.ok) {
//             console.error('Failed to fetch users:', response.status);
//             throw error(502, 'Unable to fetch users');
//         }

//         const data = await response.json();

//         const users: User[] = Array.isArray(data)
//             ? data
//             : data.users;

//         if (!Array.isArray(users)) {
//             throw error(502, 'Invalid users response');
//         }

//         return {
//             users
//         };
//     } catch (err) {
//         if (typeof err === 'object' && err !== null && 'status' in err) {
//             throw err;
//         }

//         console.error('Users API error:', err);
//         throw error(502, 'Unable to connect to the backend');
//     }
// };
