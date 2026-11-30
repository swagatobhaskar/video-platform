<script lang="ts">

    import { resolve } from "$app/paths";

    let email = $state('');
    let password = $state('');
    let confirmPassword = $state('');
    let error = $state('');

    function handleSubmit(event: SubmitEvent) {
        event.preventDefault();

        error = '';

        if (password !== confirmPassword) {
            error = 'Passwords do not match.';
            return;
        }

        console.log({ email, password });
        // Connect your signup API here.
    }
</script>

<svelte:head>
    <title>Sign up</title>
    <meta name="description" content="Create your account." />
</svelte:head>

<div class="flex min-h-[calc(100dvh-4rem)] md:min-h-[calc(100dvh-5rem)] items-center justify-center bg-white px-4">
    <div class="w-full max-w-sm">
        <div class="mb-8">
            <h1 class="text-2xl font-semibold tracking-tight text-gray-900">
                Create an account
            </h1>
            <p class="mt-2 text-sm text-gray-500">
                Enter your details to create a new account.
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
                    placeholder="Create a password"
                    autocomplete="new-password"
                    minlength="8"
                    required
                    class="w-full rounded-md border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-gray-900 focus:ring-1 focus:ring-gray-900"
                />
                <p class="mt-1.5 text-xs text-gray-500">
                    Must be at least 8 characters.
                </p>
            </div>

            <div>
                <label
                    for="confirmPassword"
                    class="mb-2 block text-sm font-medium text-gray-700"
                >
                    Confirm password
                </label>
                <input
                    id="confirmPassword"
                    type="password"
                    bind:value={confirmPassword}
                    placeholder="Confirm your password"
                    autocomplete="new-password"
                    required
                    class="w-full rounded-md border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-gray-900 focus:ring-1 focus:ring-gray-900"
                />
            </div>

            {#if error}
                <p class="text-sm text-red-600" role="alert">
                    {error}
                </p>
            {/if}

            <button
                type="submit"
                class="w-full rounded-md bg-gray-900 py-2.5 text-sm font-medium text-white transition hover:bg-gray-800"
            >
                Create account
            </button>
        </form>

        <p class="mt-6 text-center text-sm text-gray-500">
            Already have an account?
            <a
                href={resolve("/auth/login")}
                class="font-medium text-gray-900 hover:underline"
            >
                Sign in
            </a>
        </p>
    </div>
</div>