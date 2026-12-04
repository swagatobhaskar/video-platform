<script lang="ts">

	// import { page } from '$app/state';
	import { resolve } from '$app/paths';

	import { user, authReady } from '$lib/user';
	import { logout } from '$lib/auth';

	// const isActive = (path: string) => page.url.pathname === path;

	let loggingOut = $state(false);

	async function handleLogout() {
		loggingOut = true;
		try {
			await logout(); // clears the user store and redirects to /login
		} finally {
			loggingOut = false;
		}
	}
</script>

<!-- <header class="w-full min-h-16 md:h-20 border-b border-gray-300"> -->
<header class="flex h-16 w-full shrink-0 items-center border-b border-gray-300 md:h-20">
	<div class="w-5/6 flex flex-row justify-between items-center">
		<div class="p-6">
			<a
                href={resolve('/')}
                class="inline-block text-4xl font-semibold font-sans tracking-wider bg-linear-to-r
                from-blue-700 via-indigo-600 to-fuchsia-900 bg-clip-text text-transparent">
                Cartoon Dikhao
            </a>
		</div>
		<!-- Menu Buttons -->
		<nav class="flex items-center gap-6">
			<a href={resolve('/category')} class="hover:text-violet-700 text-lg">Category</a>
			<a href={resolve('/series')} class="hover:text-violet-700 text-lg">Series</a>
			{#if $authReady}
				{#if $user}
					<a href={resolve('/local-upload')} class="hover:text-violet-700 text-lg">Local Upload</a>
					<a href={resolve('/upload-history')} class="hover:text-violet-700 text-lg">My Uploads</a>
					<span class="text-sm text-gray-600">{$user.username ?? $user.email}</span>

					<button
						onclick={handleLogout}
						disabled={loggingOut}
						class="rounded-md border border-gray-300 px-3 py-1 text-lg hover:text-violet-700 disabled:opacity-50"
					>
						{loggingOut ? 'Logging out…' : 'Log out'}
					</button>
				{:else}
					<a href={resolve('/auth/login')} class="hover:text-violet-700 text-lg">Log in</a>
					<a href={resolve('/auth/signup')} class="hover:text-violet-700 text-lg">Sign up</a>
				{/if}
			{/if}
		</nav>
	</div>
</header>