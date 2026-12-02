// This lets you log errors and provide a consistent, user-friendly message
// without exposing database errors, stack traces, or internal implementation details.

import type { HandleServerError } from '@sveltejs/kit';

export const handleError: HandleServerError = ({
    error,
    event,
    status,
    message
}) => {
    console.error('Server error:', {
        error,
        url: event.url.pathname,
        status
    });

    return {
        message: 'Something went wrong. Please try again later.'
    };
};