<script lang="ts">
    import { page } from '$app/state';
    import { resolve } from "$app/paths"

    let status = $derived(page.status);

    let errorDetails = $derived.by(() => {
        switch (status) {
            case 404:
                return {
                    title: 'Page not found',
                    message: "The page you're looking for doesn't exist or may have been moved.",
                    icon: '🔍'
                };

            case 403:
                return {
                    title: 'Access denied',
                    message: "You don't have permission to access this page.",
                    icon: '🔒'
                };

            case 401:
                return {
                    title: 'Authentication required',
                    message: 'Please sign in to access this resource.',
                    icon: '🔐'
                };

            case 500:
                return {
                    title: 'Something went wrong',
                    message: 'An unexpected error occurred. Please try again later.',
                    icon: '⚠️'
                };

            default:
                return {
                    title: 'Oops! Something went wrong',
                    message: 'We encountered an unexpected problem.',
                    icon: '😕'
                };
        }
    });
</script>

<svelte:head>
    <title>{errorDetails.title} | Cartoon Dikhao</title>
</svelte:head>

<div class="min-h-screen flex items-center justify-center bg-gray-50 px-6">
    <div class="max-w-lg w-full text-center">

        <div class="text-7xl mb-6">
            {errorDetails.icon}
        </div>

        <p class="text-sm font-semibold tracking-widest text-indigo-600 uppercase mb-3">
            Error {status}
        </p>

        <h1 class="text-4xl font-bold text-gray-900 mb-4">
            {errorDetails.title}
        </h1>

        <p class="text-gray-600 leading-relaxed mb-8">
            {errorDetails.message}
        </p>

        <div class="flex justify-center gap-3">
            <a
                href={resolve("/")}
                class="rounded-lg bg-indigo-600 px-6 py-3 text-white font-medium hover:bg-indigo-700 transition"
            >
                Go to homepage
            </a>

            <button
                onclick={() => window.location.reload()}
                class="rounded-lg border border-gray-300 px-6 py-3 text-gray-700 font-medium hover:bg-gray-100 transition"
            >
                Try again
            </button>
        </div>

    </div>
</div>