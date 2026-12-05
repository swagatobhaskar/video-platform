<script lang="ts">

	// import { page } from '$app/state';
	import { resolve } from '$app/paths';
	import { onMount} from 'svelte';

	import { user, authReady } from '$lib/user';
	import { logout } from '$lib/auth';

	// const isActive = (path: string) => page.url.pathname === path;

	let loggingOut = $state(false);
	let profileOpen = $state(false);

	let profileElement = $state<HTMLDivElement | null>(null);

	function closeProfile() {
		profileOpen = false;
	}

	function handleDocumentClick(event: MouseEvent) {
		if (profileElement && !profileElement.contains(event.target as Node)) {
			closeProfile();
		}
	}

	onMount(() => {
		document.addEventListener('click', handleDocumentClick);

		return () => {
			document.removeEventListener('click', handleDocumentClick);
		};
	});

	async function handleLogout() {
		loggingOut = true;
		try {
			await logout(); // clears the user store and redirects to /login
		} finally {
			loggingOut = false;
			closeProfile();
		}
	}
</script>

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
			{#if $authReady}
				{#if $user}
					<div class="relative" bind:this={profileElement}>
						<!-- Profile icon button -->
						<button
							type="button"
							onclick={() => (profileOpen = !profileOpen)}
							aria-label="Open profile menu"
							aria-expanded={profileOpen}
							class="flex items-center justify-center rounded-full p-2 hover:bg-gray-100 transition-colors focus:outline-none
								focus:ring-2 focus:ring-violet-500"
						>
							<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" class="h-9 w-9">
								<circle cx="24" cy="16" r="9" stroke="#1C274C" stroke-width="1.8"/>
								<path d="M7 40C7 31 13 26 24 26C35 26 41 31 41 40" stroke="#1C274C" stroke-width="1.8" stroke-linecap="round"/>
							</svg>
						</button>

						<!-- Dropdown -->
						{#if profileOpen}
							<div class="absolute right-0 top-full z-50 mt-3 w-64 rounded-xl border border-gray-200 bg-white p-2 shadow-lg">
							<!-- Navigation links -->
								<div class="space-y-1 border-b border-gray-200 pb-2">
									<a href={resolve('/category')} onclick={closeProfile}
										class="block rounded-lg px-3 py-1 text-gray-700 hover:bg-violet-50 hover:text-violet-700"
									>
										Category
									</a>

									<a href={resolve('/series')} onclick={closeProfile}
										class="block rounded-lg px-3 py-1 text-gray-700 hover:bg-violet-50 hover:text-violet-700"
									>
										Series
									</a>

									<a href={resolve('/local-upload')} onclick={closeProfile}
										class="block rounded-lg px-3 py-1 text-gray-700 hover:bg-violet-50 hover:text-violet-700"
									>
										Local Upload
									</a>

									<a href={resolve('/upload-history')} onclick={closeProfile}
										class="block rounded-lg px-3 py-1 text-gray-700 hover:bg-violet-50 hover:text-violet-700"
									>
										My Uploads
									</a>
								</div>

								<!-- User Information -->
								<div class="p-2 mb-3 border-b border-gray-200">
									<p class="font-semibold text-gray-800">
										{$user.username ?? $user.role}
									</p>
									<p class="mt-1 break-all text-sm text-gray-500">
										{$user.email}
									</p>
								</div>

								<!-- Logout -->
								 <button
								 	type="button"
									onclick={handleLogout}
									disabled={loggingOut}
									class="w-full rounded-lg px-3 py-2 text-left text-sm font-medium text-red-600
										hover:bg-red-50 transition-colors disabled:opacity-50 cursor-pointer"
								>
									{loggingOut ? 'Logging out…' : 'Log out'}
								</button>
							</div>
						{/if}
					</div>
				{:else}
					<a href={resolve('/category')} class="hover:text-violet-700 text-lg">Category</a>
					<a href={resolve('/series')} class="hover:text-violet-700 text-lg">Series</a>
					<a href={resolve('/auth/login')} class="hover:text-violet-700 text-lg">Log in</a>
					<a href={resolve('/auth/signup')} class="hover:text-violet-700 text-lg">Sign up</a>
				{/if}
			{/if}
		</nav>
	</div>
</header>
