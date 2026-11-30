<script lang="ts">
    import { resolve } from "$app/paths";
    import { goto } from '$app/navigation';
	import { login } from '$lib/auth';

    let email = $state('');
    let password = $state('');
    let error = $state('');

    async function handleSubmit() {
        try {
			await login(email, password);
			await goto(resolve('/'));
		} catch (e) {
			error = (e as Error).message;
		}

        // Connect your login API here.
    }
</script>

<svelte:head>
    <title>Login</title>
    <meta name="description" content="Login to your account." />
</svelte:head>

<div class="flex min-h-[calc(100dvh-4rem)] md:min-h-[calc(100dvh-5rem)] items-center justify-center bg-white px-4">
    <div class="w-full max-w-sm">
        <div class="mb-8">
            <h1 class="text-2xl font-semibold tracking-tight text-gray-900">
                Welcome back
            </h1>
            <p class="mt-2 text-sm text-gray-500">
                Enter your details to sign in to your account.
            </p>
        </div>

        <form onsubmit={handleSubmit} class="space-y-5">
            <div>
                <label
                    for="email"
                    class="mb-2 block text-sm font-medium text-gray-700"
                >
                    Email
                </label>
                <input
                    id="email"
                    type="email"
                    bind:value={email}
                    placeholder="you@example.com"
                    autocomplete="email"
                    required
                    class="w-full rounded-md border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-gray-900 focus:ring-1 focus:ring-gray-900"
                />
            </div>

            <div>
                <label
                    for="password"
                    class="mb-2 block text-sm font-medium text-gray-700"
                >
                    Password
                </label>
                <input
                    id="password"
                    type="password"
                    bind:value={password}
                    placeholder="Enter your password"
                    autocomplete="current-password"
                    required
                    class="w-full rounded-md border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-gray-900 focus:ring-1 focus:ring-gray-900"
                />
            </div>

            <button
                type="submit"
                class="w-full rounded-md bg-gray-900 py-2.5 text-sm font-medium text-white transition hover:bg-gray-800"
            >
                Sign in
            </button>
        </form>

        {#if error}<p>{error}</p>{/if}
        
        <p class="mt-6 text-center text-sm text-gray-500">
            Don't have an account?
            <a
                href={resolve("/auth/signup")}
                class="font-medium text-gray-900 hover:underline"
            >
                Sign up
            </a>
        </p>
    </div>
</div>