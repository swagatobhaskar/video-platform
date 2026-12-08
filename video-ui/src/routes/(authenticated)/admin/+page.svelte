
<script lang="ts">
    import type { PageData } from './$types';
    import { invalidate } from '$app/navigation';

    let { data }: { data: PageData } = $props();

    import { apiFetch } from "$lib/api";

    let search = $state('');
    let roleFilter = $state<'all' | 'admin' | 'user'>('all');
    let sortBy = $state<'created_at' | 'email'>('created_at');
    let sortDirection = $state<'asc' | 'desc'>('desc');

    let changingRole = $state(false);

    const users = $derived(data.users);

    const filteredUsers = $derived.by(() => {
        let result = [...users];

        if (search.trim()) {
            const query = search.toLowerCase().trim();

            result = result.filter((user) =>
                user.email.toLowerCase().includes(query) ||
                user.username?.toLowerCase().includes(query) ||
                user.id.toLowerCase().includes(query)
            );
        }

        if (roleFilter !== 'all') {
            result = result.filter(
                (user) => user.role === roleFilter
            );
        }

        result.sort((a, b) => {
            const comparison = sortBy === 'email'
                ? a.email.localeCompare(b.email)
                : new Date(a.created_at).getTime() -
                  new Date(b.created_at).getTime();

            return sortDirection === 'asc'
                ? comparison
                : -comparison;
        });

        return result;
    });

    const adminCount = $derived(
        users.filter((user) => user.role === 'admin').length
    );

    const regularUserCount = $derived(
        users.filter((user) => user.role === 'user').length
    );

    function toggleSort(field: 'created_at' | 'email') {
        if (sortBy === field) {
            sortDirection = sortDirection === 'asc' ? 'desc' : 'asc';
        } else {
            sortBy = field;
            sortDirection = 'asc';
        }
    }

    function formatDate(date: string) {
        return new Intl.DateTimeFormat('en', {
            day: 'numeric',
            month: 'short',
            year: 'numeric'
        }).format(new Date(date));
    }

    function initials(username: string | null, email: string) {
        const value = username || email.split('@')[0];

        return value
            .split(/[._\s-]/)
            .filter(Boolean)
            .slice(0, 2)
            .map((part) => part[0].toUpperCase())
            .join('');
    }

    async function updateUserRole(userId: string, newRole: 'admin' | 'user') {
        changingRole = true;

        try{
            const resp = await apiFetch(`/api/user/${userId}/role`, {
                method: 'PATCH',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ role: newRole })
            });

            if (!resp.ok) {
                throw new Error("Couldn't change role.");
            }

            // Reload data from +page.ts
            await invalidate('app:users');
            
        } catch (err) {
            console.error(err);
            return err instanceof Error ? err.message : String(err);
        } finally {
            changingRole = false;
        }
    }
    
</script>

<svelte:head>
    <title>Users | Admin</title>
    <meta name="description" content="Manage internal users." />
</svelte:head>

<div class="mx-auto max-w-360 px-4 py-8 sm:px-6 lg:px-12">
    <!-- Header -->
    <header class="mb-4 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
            <div class="mb-3 text-xs text-gray-400">
                Administration / Users
            </div>

            <!-- <h1 class="text-2xl font-semibold tracking-tight text-gray-900">
                Users
            </h1>

            <p class="mt-2 text-sm text-gray-500">
                Manage and view all internal users.
            </p> -->
        </div>

        <!-- <div class="w-fit rounded-md border border-gray-200 bg-white px-3 py-2 text-xs text-gray-600">
            {users.length} total users
        </div> -->
    </header>

    <!-- Statistics -->
    <section class="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div class="rounded-lg border border-gray-200 bg-white p-5">
            <p class="text-sm text-gray-500">Total users</p>
            <p class="mt-3 text-3xl font-semibold tracking-tight text-gray-900">
                {users.length}
            </p>
            <p class="mt-1 text-xs text-gray-400">All accounts</p>
        </div>

        <div class="rounded-lg border border-gray-200 bg-white p-5">
            <p class="text-sm text-gray-500">Administrators</p>
            <p class="mt-3 text-3xl font-semibold tracking-tight text-gray-900">
                {adminCount}
            </p>
            <p class="mt-1 text-xs text-gray-400">Admin accounts</p>
        </div>

        <div class="rounded-lg border border-gray-200 bg-white p-5">
            <p class="text-sm text-gray-500">Regular users</p>
            <p class="mt-3 text-3xl font-semibold tracking-tight text-gray-900">
                {regularUserCount}
            </p>
            <p class="mt-1 text-xs text-gray-400">Standard accounts</p>
        </div>
    </section>

    <!-- Users table -->
    <section class="overflow-hidden rounded-lg border border-gray-200 bg-white">
        <div class="px-6 py-5">
            <h2 class="text-base font-semibold text-gray-900">
                All users
            </h2>
            <p class="mt-1 text-xs text-gray-500">
                View and manage registered accounts.
            </p>
        </div>

        <!-- Toolbar -->
        <div class="flex flex-col justify-between gap-3 border-y border-gray-100 px-4 py-3 sm:flex-row sm:px-6">
            <div class="flex w-full items-center gap-2 rounded-md border border-gray-200 px-3 sm:max-w-md">
                <svg
                    class="h-4 w-4 shrink-0 text-gray-400"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    aria-hidden="true"
                >
                    <circle cx="11" cy="11" r="7" />
                    <path d="m16 16 4 4" />
                </svg>

                <input
                    type="search"
                    placeholder="Search by email, username or ID..."
                    bind:value={search}
                    class="w-full border-0 bg-transparent py-2.5 text-sm text-gray-700 outline-none placeholder:text-gray-400 focus:ring-0"
                />
            </div>

            <select
                bind:value={roleFilter}
                class="w-full rounded-md border border-gray-200 bg-white px-3 py-2 text-sm text-gray-600 outline-none focus:border-gray-400 sm:w-44"
            >
                <option value="all">All roles</option>
                <option value="admin">Administrators</option>
                <option value="user">Regular users</option>
            </select>
        </div>

        <!-- Table -->
        <div class="overflow-x-auto">
            <table class="w-full whitespace-nowrap text-left">
                <thead class="bg-gray-50">
                    <tr>
                        <th class="px-6 py-3 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                            User
                        </th>

                        <th class="px-6 py-3 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                            <button
                                class="inline-flex items-center gap-2 hover:text-gray-900"
                                onclick={() => toggleSort('email')}
                            >
                                Email
                                <span>
                                    {sortBy === 'email'
                                        ? (sortDirection === 'asc' ? '↑' : '↓')
                                        : '↕'}
                                </span>
                            </button>
                        </th>

                        <th class="px-6 py-3 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                            Role
                        </th>

                        <th class="px-6 py-3 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                            <button
                                class="inline-flex items-center gap-2 hover:text-gray-900"
                                onclick={() => toggleSort('created_at')}
                            >
                                Joined
                                <span>
                                    {sortBy === 'created_at'
                                        ? (sortDirection === 'asc' ? '↑' : '↓')
                                        : '↕'}
                                </span>
                            </button>
                        </th>

                        <th class="px-6 py-3 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                            Last updated
                        </th>
                    </tr>
                </thead>

                <tbody class="divide-y divide-gray-100">
                    {#each filteredUsers as user (user.id)}
                        <tr class="transition-colors hover:bg-gray-50/70">
                            <td class="px-6 py-4">
                                <div class="flex items-center gap-3">
                                    <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gray-100 text-xs font-semibold text-gray-600">
                                        {initials(user.username, user.email)}
                                    </div>

                                    <div class="flex flex-col gap-1">
                                        <span class="text-sm font-medium text-gray-800">
                                            {user.username || 'Unnamed user'}
                                        </span>
                                        <span class="text-[11px] text-gray-400">
                                            ID: {user.id}
                                        </span>
                                    </div>
                                </div>
                            </td>

                            <td class="px-6 py-4 text-sm text-gray-600">
                                {user.email}
                            </td>

                            <td class="px-6 py-4">
                                <span
                                    class="inline-flex items-center gap-2 rounded-md px-2.5 py-1 text-xs font-medium"
                                    class:bg-purple-50={user.role === 'admin'}
                                    class:text-purple-700={user.role === 'admin'}
                                    class:bg-green-50={user.role === 'user'}
                                    class:text-green-700={user.role === 'user'}
                                >
                                    <!-- <span
                                        class="h-1.5 w-1.5 rounded-full"
                                        class:bg-purple-500={user.role === 'admin'}
                                        class:bg-green-500={user.role === 'user'}
                                    ></span> -->

                                    {user.role === 'admin' ? 'Admin' : 'User'}
                                </span>
                                <div class="mt-2">
                                    <button
                                        class="text-xs font-medium text-blue-600 hover:text-blue-800 cursor-pointer disabled:opacity-50"
                                        disabled={changingRole}
                                        onclick={() => updateUserRole(
                                            user.id,
                                            user.role === 'admin' ? 'user' : 'admin'
                                        )}
                                    >
                                        <!-- {user.role === 'admin' ? 'Make User' : 'Make Admin'} -->
                                        {changingRole ? 'Updating...' : user.role === 'admin' ? 'Make User' : 'Make Admin'}
                                    </button>
                                </div>
                            </td>

                            <td class="px-6 py-4 text-sm text-gray-500">
                                {formatDate(user.created_at)}
                            </td>

                            <td class="px-6 py-4 text-sm text-gray-500">
                                {formatDate(user.updated_at)}
                            </td>
                        </tr>
                    {:else}
                        <tr>
                            <td colspan="5" class="px-6 py-16 text-center">
                                <p class="text-sm font-medium text-gray-800">
                                    No users found
                                </p>
                                <p class="mt-1 text-xs text-gray-400">
                                    {search || roleFilter !== 'all'
                                        ? 'Try adjusting your search or filters.'
                                        : 'There are no registered users yet.'}
                                </p>
                            </td>
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>

        <!-- Footer -->
        <div class="border-t border-gray-100 px-6 py-4">
            <p class="text-xs text-gray-400">
                Showing {filteredUsers.length} of {users.length} users
            </p>
        </div>
    </section>
</div>
