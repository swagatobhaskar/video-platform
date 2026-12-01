import { error } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

import type { User } from '$lib/types/User';

export const load: PageServerLoad = async ({ fetch }) => {
    try {
        const response = await fetch('/api/user/all', {
            headers: {
                "Accept": 'application/json',
                "Content-Type": 'application/json'
                // Add your backend authentication headers here.
            }
        });

        if (!response.ok) {
            console.error('Failed to fetch users:', response.status);
            throw error(502, 'Unable to fetch users');
        }

        const data = await response.json();

        const users: User[] = Array.isArray(data)
            ? data
            : data.users;

        if (!Array.isArray(users)) {
            throw error(502, 'Invalid users response');
        }

        return {
            users
        };
    } catch (err) {
        if (typeof err === 'object' && err !== null && 'status' in err) {
            throw err;
        }

        console.error('Users API error:', err);
        throw error(502, 'Unable to connect to the backend');
    }
};
