<script lang="ts">
    let { data } = $props();
    import { capitalize } from '$lib/utils/TextUtils.js';
    // import { formatDate } from '$lib/utils/DateUtils.js';
	import type { SeriesDetail } from '$lib/types/Series.js';
	import { resolve } from '$app/paths';
    let seriesDetail: SeriesDetail = $derived(data.series);
</script>

<svelte:head>
    <title>{capitalize(seriesDetail.name)} | Video Series</title>
    <meta
        name="description"
        content={`Explore videos in the ${seriesDetail.name} series.`}
    />
</svelte:head>

<div class="min-h-screen bg-gray-50">
    <div class="max-w-6xl mx-auto px-5 py-10 sm:px-8">

        <!-- Page Header -->
        <div class="mb-8">

            <div class="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-2">
                <div>
                    <nav aria-label="Breadcrumb" class="mb-2">
                        <ol class="flex items-center gap-2 text-md">
                            <li>
                                <a
                                    href={resolve('/series')}
                                    class="font-medium text-indigo-600 hover:text-indigo-800 transition-colors"
                                >
                                    Series
                                </a>
                            </li>

                            <li aria-hidden="true" class="text-gray-400">
                                /
                            </li>

                            <li>
                                <span class="text-gray-500" aria-current="page">
                                    {capitalize(seriesDetail.name)}
                                </span>
                            </li>
                        </ol>
                    </nav>
                </div>

                <div class="inline-flex items-center gap-2 self-start rounded-lg bg-white border border-gray-200 px-4 py-2 shadow-sm">
                    <svg
                        xmlns="http://www.w3.org/2000/svg"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.8"
                        class="w-5 h-5 text-indigo-600"
                    >
                        <path d="M15 10l5-3v10l-5-3z" />
                        <rect x="3" y="5" width="12" height="14" rx="2" />
                    </svg>

                    <span class="text-sm font-semibold text-gray-700">
                        {seriesDetail.videos.length}
                        {seriesDetail.videos.length === 1 ? 'Video' : 'Videos'}
                    </span>
                </div>
            </div>
        </div>

        <div class="border-b border-gray-200 mb-8"></div>

        <!-- Video Grid -->
        {#if seriesDetail.videos.length === 0}
            <div class="flex flex-col items-center justify-center text-center bg-white border border-gray-200 rounded-2xl py-20 px-6">
                <div class="w-16 h-16 rounded-full bg-indigo-50 flex items-center justify-center mb-5">
                    <svg
                        xmlns="http://www.w3.org/2000/svg"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.5"
                        class="w-8 h-8 text-indigo-500"
                    >
                        <rect x="3" y="5" width="18" height="14" rx="2" />
                        <path d="m10 9 5 3-5 3z" />
                    </svg>
                </div>

                <h2 class="text-xl font-semibold text-gray-900">
                    No videos yet
                </h2>

                <p class="text-gray-500 mt-2 max-w-sm">
                    There are currently no videos in this series.
                </p>
            </div>
        {:else}
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
                {#each seriesDetail.videos as video (video.id)}
                    <article
                        class="group bg-white rounded-lg overflow-hidden border border-gray-200 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition-all duration-300"
                    >
                        <!-- Thumbnail -->
                        <div class="relative aspect-video overflow-hidden bg-gray-100">
                            <img
                                src={video.thumbnail_key}
                                alt={capitalize(video.title)}
                                loading="lazy"
                                class="w-full h-full object-cover group-hover:scale-102 transition-transform duration-500"
                            />
                        </div>

                        <!-- Video Details -->
                        <div class="p-5">
                            <h2 class="font-semibold text-gray-900 text-lg leading-snug line-clamp-2 group-hover:text-indigo-600 transition-colors">
                                {capitalize(video.title)}
                            </h2>

                            <p class="text-xs text-gray-400 mt-3">
                                Part of {capitalize(seriesDetail.name)}
                            </p>
                        </div>
                    </article>
                {/each}
            </div>
        {/if}
    </div>
</div>
