import { error } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ params, fetch, depends }) => {
    depends('app:category');

    const res = await fetch(`http://backend:8000/api/category/${params.id}`);

    if (res.status === 404) error(404, 'Category not found');
    if (!res.ok) error(502, 'Failed to fetch category');

    return {category: await res.json() };
};