import type { PageServerLoad } from './$types';
// import { API_URL } from '$env/static/private';
// import { env } from '$env/dynamic/private';

export const load: PageServerLoad = async ({fetch}) => {
    // Use depends() when you want to invalidate a specific load dependency instead of rerunning every active load function.

    const response = await fetch('http://backend:8000/api/category');

    if (!response.ok) {
        throw new Error('Failed to fetch categories');
    }

    const categories = await response.json();

    return {
        categories
    };
};