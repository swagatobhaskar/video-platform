<script lang="ts">
    import { goto } from "$app/navigation";
    import { resolve } from "$app/paths";
    import { loadUser } from "$lib/auth";

    let username = $state('');
    let email = $state('');
    let password = $state('');
    let confirmPassword = $state('');
    
    let loading = $state(false);
    let serverError = $state('');
    // let success = $state(false);

    // Reactive validation
    let emailError = $derived(
        email.length > 0 && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
            ? 'Please enter a valid email address.'
            : ''
    );

    let usernameError = $derived(
        username.length > 0 && username.length < 3
            ? 'Username should be minimum of three characters.'
            : ''
    );

    let isUsernameValid = $derived(
        username.trim().length >= 3
    );

    let passwordError = $derived(
        password.length > 0 && password.length < 8
            ? 'Password should be minimum of eight characters.'
            : ''
    );

    let confirmPasswordError = $derived(
        confirmPassword.length > 0 && password !== confirmPassword
            ? 'Passwords do not match.'
            : ''
    );

    let isEmailValid = $derived(
        /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
    );

    let isPasswordValid = $derived(password.length >= 8);

    let isFormValid = $derived(
        isEmailValid &&
        isPasswordValid &&
        password === confirmPassword &&
        isUsernameValid
    );

    async function handleSignup(event: SubmitEvent) {
        event.preventDefault();

        serverError = '';

        // Not required since fields are required
        // if ( !email.trim() || !password.trim()) {
        //     serverError = "Please insert both email and password";
        //     return;
        // }

        if (!isFormValid) return;

        loading = true;

        try {
            const response = await fetch(`/api/auth/signup`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password, username: username.trim(), }),
            });

            // const data = await response.json();

            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.detail || "Signup failed. Please try again.");
            }
            await loadUser();
            await goto(resolve("/"));
            
            // email = '';
            // password = '';

        } catch (err) {
            serverError = err instanceof Error ? err.message : 'Something went wrong.';
        } finally {
            loading = false;
        }
    }
</script>

<svelte:head>
    <title>Sign up | Create an Account</title>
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

        <form onsubmit={handleSignup} class="space-y-5">
            <div>
                <label
                    for="username"
                    class="mb-2 block text-sm font-medium text-gray-700"
                >
                    Username
                </label>
                <input
                    id="username"
                    type="text"
                    bind:value={username}
                    placeholder="Choose a username"
                    minlength="3"
                    required
                    class="w-full rounded-md border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-gray-900 focus:ring-1 focus:ring-gray-900"
                />

                {#if usernameError}
                    <p class="mt-1.5 text-xs text-red-600">
                        {usernameError}
                    </p>
                {/if}
            </div>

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

                {#if emailError}
                    <p class="mt-1.5 text-xs text-red-600">
                        {emailError}
                    </p>
                {/if}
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

                {#if passwordError}
                    <p class="mt-1.5 text-xs text-red-600">
                        {passwordError}
                    </p>
                {/if}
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

                {#if confirmPasswordError}
                    <p class="mt-1.5 text-xs text-red-600">
                        {confirmPasswordError}
                    </p>
                {/if}
            </div>

            {#if serverError}
                <p class="text-sm text-red-600" role="alert">
                    {serverError}
                </p>
            {/if}

            <button
                type="submit"
                disabled={loading || !isFormValid}
                class="w-full rounded-md bg-gray-900 py-2.5 text-sm font-medium text-white transition hover:bg-gray-800"
            >
                {#if loading}
                    Creating account...
                {:else}
                    Create account
                {/if}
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