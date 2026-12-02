<script lang="ts">
    let { data } = $props();
    import { resolve } from "$app/paths";

    import { capitalize } from '$lib/utils/TextUtils.js';
    import { formatDate } from '$lib/utils/DateUtils.js';
	import type { Series } from '$lib/types/Series.js';
    
    let series: Series[] = $derived(data.series ?? []);
</script>

<svelte:head>
    <title>All Series</title>
    <meta
        name="description"
        content="Explore all video series."
    />
</svelte:head>

<div class="min-h-screen bg-gray-50">
    <div class="max-w-6xl mx-auto px-5 py-10 sm:px-8">

        <!-- Page Header -->
        <div class="mb-8">

            <div class="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
                <div>
                    <h1 class="text-3xl sm:text-4xl font-bold tracking-tight text-gray-900">
                        All Series
                    </h1>
                </div>

                <p class="text-sm text-gray-500">
                    {series.length} {series.length === 1 ? 'series' : 'series'} available
                </p>
            </div>
        </div>

        <!-- Series Grid -->
        {#if series.length === 0}
            <div class="bg-white border border-gray-200 rounded-xl p-10 text-center">
                <div class="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-indigo-50">
                    <svg
                        xmlns="http://www.w3.org/2000/svg"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke-width="1.5"
                        stroke="currentColor"
                        class="h-7 w-7 text-indigo-600"
                    >
                        <path
                            stroke-linecap="round"
                            stroke-linejoin="round"
                            d="M3.75 5.25h16.5v13.5H3.75zM3.75 9h16.5"
                        />
                    </svg>
                </div>

                <h2 class="text-lg font-semibold text-gray-900">
                    No series found
                </h2>

                <p class="mt-1 text-sm text-gray-500">
                    There are no video series available right now.
                </p>
            </div>
        {:else}
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
                {#each series as s (s.id)}
                    <a
                        href={resolve(`/series/${s.id}`)}
                        data-sveltekit-preload-data="hover"
                        class="group block bg-white border border-gray-200 rounded-xl p-5 transition-all duration-200 hover:border-indigo-300 hover:shadow-md hover:-translate-y-0.5"
                    >
                        <div class="flex items-end justify-end gap-3">
                            <svg
                                xmlns="http://www.w3.org/2000/svg"
                                fill="none"
                                viewBox="0 0 24 24"
                                stroke-width="1.7"
                                stroke="currentColor"
                                class="h-5 w-5 text-gray-400 transition-transform group-hover:translate-x-1 group-hover:text-indigo-600"
                            >
                                <path
                                    stroke-linecap="round"
                                    stroke-linejoin="round"
                                    d="M13.5 4.5 21 12m0 0-7.5 7.5M21 12H3"
                                />
                            </svg>
                        </div>

                        <h2 class="mt-2 text-xl font-semibold text-gray-900 group-hover:text-indigo-600 transition-colors">
                            {capitalize(s.name)}
                        </h2>

                        <div class="mt-4 pt-4 border-t border-gray-100 flex items-center justify-between">
                            <p class="text-sm text-gray-500">
                                Created {formatDate(s.created_at)}
                            </p>

                            <!-- <span class="text-xs font-medium text-indigo-600 bg-indigo-50 px-2.5 py-1 rounded-full">
                                {s.video_count} videos
                            </span> -->
                        </div>
                    </a>
                {/each}
            </div>
        {/if}
    </div>
</div>
