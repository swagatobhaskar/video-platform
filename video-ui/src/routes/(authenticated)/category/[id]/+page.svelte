<script lang="ts">
    let { data } = $props();
    import { resolve } from '$app/paths';
    import { capitalize } from '$lib/utils/TextUtils.js';
    import { formatDate } from '$lib/utils/DateUtils.js';
	import type { CategoryDetail } from '$lib/types/Category.js';
    
    let category: CategoryDetail = $derived(data.category);
    let editName = $state<boolean>(false);
    let newName = $state<string>('');
    let nameChangeError = $state<string>('');

    function handleEditName() {
        editName = true;
        newName = data.category.name;
    }

    const handleNameChange = async () => {
        if (!newName.trim()) return;

        // It has to be FormData since the backend accepts it as Form
        // It doesn't require setting header in request
        const formData = new FormData();
        formData.append('name', newName);

        try {
            const resp = await fetch(`/api/category/${data.category.id}`, {     // or will it be http://backend:8000/api/category/<id> or http://localhost/api/category/<id> ?
                method: 'PATCH',
                body: formData
            });

            if (!resp.ok) {
                const error = await resp.json();
                nameChangeError = error.detail ?? 'Update failed';
                return;
            }

            const updatedCategory = await resp.json();

            category.name = updatedCategory.name;
            category.updated_at = updatedCategory.updated_at;

            editName = false;
        } catch (err) {
            nameChangeError = err instanceof Error ? err.message : String(err);
        }
    }

</script>

<svelte:head>
    <title>{capitalize(category.name)} | Cartoon Categories</title>
    <meta
        name="description"
        content={`Cartoon video category ${category.name}.`}
    />
</svelte:head>

<!-- <div class="w-4/5 mx-auto mt-5">
    <div class="flex flex-row"> -->

        <!-- Left Section: Image + Name with edit and delete option -->
        <!-- <section class="w-1/4 h-screen">
            <div class="relative">
                <img 
                    src={category.r2_category_image_key}
                    alt={category.name }
                    height="600"
                    width="600"
                    class="flex-none aspect-square w-full object-cover rounded-md"
                />
                <div class="absolute bottom-5 right-5 z-50 p-2 bg-white rounded-md">
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="size-6">
                        <path stroke-linecap="round" stroke-linejoin="round" d="m16.862 4.487 1.687-1.688a1.875 1.875 0 1 1 2.652 2.652L6.832 19.82a4.5 4.5 0 0 1-1.897 1.13l-2.685.8.8-2.685a4.5 4.5 0 0 1 1.13-1.897L16.863 4.487Zm0 0L19.5 7.125" />
                    </svg>
                </div>
            </div>

            <div class="space-y-3 mt-2">
                {#if editName}
                    <div class="flex items-center gap-3 w-full my-1">
                        <input
                            type="text"
                            bind:value={newName}
                            class="border rounded px-2 py-1"
                        />

                        <button class="bg-indigo-500 text-white px-3 py-1 rounded" onclick={handleNameChange}>
                            Save
                        </button>

                        <button
                            class="bg-gray-600 text-white px-3 py-1 rounded"
                            onclick={() => editName = false}
                        >
                            Cancel
                        </button>
                        {#if nameChangeError}
                            {nameChangeError}
                        {/if}
                    </div>
                {:else}
                    <h1 class="font-bold text-gray-700 text-4xl flex flex-row space-x-10 relative">
                        {capitalize(category.name)}
                        <button aria-label="Edit category name" onclick={handleEditName} class="absolute left-40 p-2 bg-white rounded-md shadow-sm shadow-gray-300">
                            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="size-6">
                                <path stroke-linecap="round" stroke-linejoin="round" d="m16.862 4.487 1.687-1.688a1.875 1.875 0 1 1 2.652 2.652L6.832 19.82a4.5 4.5 0 0 1-1.897 1.13l-2.685.8.8-2.685a4.5 4.5 0 0 1 1.13-1.897L16.863 4.487Zm0 0L19.5 7.125" />
                            </svg>
                        </button>
                    </h1>
                {/if}
                <p>Created at: {formatDate(category.created_at)}</p>
                <p>Updated at: {formatDate(category.updated_at)}</p>
            </div>
        </section> -->

        <!-- Right section: Linked Videos -->
        <!-- <section class="w-3/4 ml-10 text-left">
            <p class="text-4xl font-semibold">Videos in {capitalize(category.name)} category</p>
            {#each category.videos as video (video.id)}
                <div class="">
                    <img src={video.thumbnail_object_key} alt="thumbnail" />
                    <p>{video.id}</p>
                    <p>{video.title}</p>
                </div>
            {/each}
        </section>
    </div>
    
</div> -->


<div class="min-h-screen bg-gray-50">
    <div class="max-w-6xl mx-auto px-5 py-10 sm:px-8">

        <!-- Breadcrumb -->
        <nav aria-label="Breadcrumb" class="mb-6">
            <ol class="flex items-center gap-2 text-sm">
                <li>
                    <a
                        href={resolve('/category')}
                        class="font-medium text-indigo-600 hover:text-indigo-800 transition-colors"
                    >
                        Categories
                    </a>
                </li>
                <li aria-hidden="true" class="text-gray-400">/</li>
                <li>
                    <span class="text-gray-500" aria-current="page">
                        {capitalize(category.name)}
                    </span>
                </li>
            </ol>
        </nav>

        <!-- Page Layout -->
        <div class="grid grid-cols-1 lg:grid-cols-4 gap-8">

            <!-- Left: Category Information -->
            <aside class="lg:col-span-1">
                <div class="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">

                    <!-- Category Image -->
                    <div class="relative aspect-square bg-gray-100">
                        {#if category.r2_category_image_key}
                            <img
                                src={category.r2_category_image_key}
                                alt={category.name}
                                class="h-full w-full object-cover"
                            />
                        {:else}
                            <div class="flex h-full items-center justify-center text-gray-300">
                                <svg
                                    xmlns="http://www.w3.org/2000/svg"
                                    fill="none"
                                    viewBox="0 0 24 24"
                                    stroke-width="1.5"
                                    stroke="currentColor"
                                    class="h-16 w-16"
                                >
                                    <path
                                        stroke-linecap="round"
                                        stroke-linejoin="round"
                                        d="M3.75 3.75h16.5v16.5H3.75z"
                                    />
                                </svg>
                            </div>
                        {/if}

                        <!-- Edit Image Button -->
                        <button
                            type="button"
                            aria-label="Edit category image"
                            class="absolute bottom-3 right-3 flex h-10 w-10 items-center justify-center rounded-lg bg-white text-gray-700 shadow-md hover:bg-indigo-50 hover:text-indigo-600 transition-colors"
                        >
                            <svg
                                xmlns="http://www.w3.org/2000/svg"
                                fill="none"
                                viewBox="0 0 24 24"
                                stroke-width="1.5"
                                stroke="currentColor"
                                class="h-5 w-5"
                            >
                                <path
                                    stroke-linecap="round"
                                    stroke-linejoin="round"
                                    d="m16.862 4.487 1.687-1.688a1.875 1.875 0 1 1 2.652 2.652L6.832 19.82a4.5 4.5 0 0 1-1.897 1.13l-2.685.8.8-2.685a4.5 4.5 0 0 1 1.13-1.897L16.863 4.487Zm0 0L19.5 7.125"
                                />
                            </svg>
                        </button>
                    </div>

                    <!-- Category Details -->
                    <div class="p-5">
                        {#if editName}
                            <div class="space-y-3">
                                <label
                                    for="category-name"
                                    class="block text-sm font-medium text-gray-700"
                                >
                                    Category name
                                </label>

                                <input
                                    id="category-name"
                                    type="text"
                                    bind:value={newName}
                                    class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                                />

                                <div class="flex gap-2">
                                    <button
                                        type="button"
                                        onclick={handleNameChange}
                                        class="flex-1 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 transition-colors"
                                    >
                                        Save
                                    </button>

                                    <button
                                        type="button"
                                        onclick={() => editName = false}
                                        class="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors"
                                    >
                                        Cancel
                                    </button>
                                </div>

                                {#if nameChangeError}
                                    <p class="text-sm text-red-600">
                                        {nameChangeError}
                                    </p>
                                {/if}
                            </div>
                        {:else}
                            <div class="flex items-start justify-between gap-2">
                                <h1 class="text-2xl font-bold tracking-tight text-gray-900">
                                    {capitalize(category.name)}
                                </h1>

                                <button
                                    type="button"
                                    aria-label="Edit category name"
                                    onclick={handleEditName}
                                    class="shrink-0 rounded-lg p-2 text-gray-400 hover:bg-indigo-50 hover:text-indigo-600 transition-colors"
                                >
                                    <svg
                                        xmlns="http://www.w3.org/2000/svg"
                                        fill="none"
                                        viewBox="0 0 24 24"
                                        stroke-width="1.5"
                                        stroke="currentColor"
                                        class="h-5 w-5"
                                    >
                                        <path
                                            stroke-linecap="round"
                                            stroke-linejoin="round"
                                            d="m16.862 4.487 1.687-1.688a1.875 1.875 0 1 1 2.652 2.652L6.832 19.82a4.5 4.5 0 0 1-1.897 1.13l-2.685.8.8-2.685a4.5 4.5 0 0 1 1.13-1.897L16.863 4.487Zm0 0L19.5 7.125"
                                        />
                                    </svg>
                                </button>
                            </div>
                        {/if}

                        <div class="mt-5 space-y-3 border-t border-gray-100 pt-4">
                            <div>
                                <p class="text-xs font-medium uppercase tracking-wider text-gray-400">
                                    Created
                                </p>
                                <p class="mt-1 text-sm text-gray-600">
                                    {formatDate(category.created_at)}
                                </p>
                            </div>

                            <div>
                                <p class="text-xs font-medium uppercase tracking-wider text-gray-400">
                                    Last updated
                                </p>
                                <p class="mt-1 text-sm text-gray-600">
                                    {formatDate(category.updated_at)}
                                </p>
                            </div>

                            <div>
                                <p class="text-xs font-medium uppercase tracking-wider text-gray-400">
                                    Total videos
                                </p>
                                <p class="mt-1 text-sm font-semibold text-indigo-600">
                                    {category.videos?.length ?? 0} videos
                                </p>
                            </div>
                        </div>
                    </div>
                </div>
            </aside>

            <!-- Right: Linked Videos -->
            <section class="lg:col-span-3">

                <!-- Section Header -->
                <div class="mb-6">
                    <div class="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
                        <div>
                            <h2 class="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-gray-900">
                                Videos in {capitalize(category.name)}
                            </h2>
                        </div>

                        <span class="inline-flex w-fit items-center rounded-full bg-indigo-50 px-3 py-1.5 text-sm font-medium text-indigo-700">
                            {category.videos?.length ?? 0} videos
                        </span>
                    </div>
                </div>

                <!-- Video Grid -->
                {#if !category.videos || category.videos.length === 0}
                    <div class="rounded-xl border border-gray-200 bg-white p-10 text-center">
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
                                    d="m15.75 10.5 4.72-2.36a.75.75 0 0 1 1.08.67v6.38a.75.75 0 0 1-1.08.67l-4.72-2.36M4.5 18.75h9a2.25 2.25 0 0 0 2.25-2.25v-9A2.25 2.25 0 0 0 13.5 5.25h-9A2.25 2.25 0 0 0 2.25 7.5v9a2.25 2.25 0 0 0 2.25 2.25Z"
                                />
                            </svg>
                        </div>

                        <h3 class="text-lg font-semibold text-gray-900">
                            No videos yet
                        </h3>

                        <p class="mt-1 text-sm text-gray-500">
                            There are no videos assigned to this category.
                        </p>
                    </div>
                {:else}
                    <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-5">
                        {#each category.videos as video (video.id)}
                            <a
                                href={resolve(`/video/${video.id}`)}
                                class="group overflow-hidden rounded-xl border border-gray-200 bg-white transition-all
                                    duration-200 hover:-translate-y-0.5 hover:border-indigo-300 hover:shadow-md"
                            >
                                <!-- Video Thumbnail -->
                                <div class="aspect-video overflow-hidden bg-gray-100">
                                    <img
                                        src={video.thumbnail_key}
                                        alt={video.title}
                                        loading="lazy"
                                        class="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
                                    />
                                </div>

                                <!-- Video Information -->
                                <div class="p-4">
                                    <h3 class="text-base font-semibold text-gray-900 line-clamp-2">
                                        {capitalize(video.title)}
                                    </h3>
                                </div>
                            </a>
                        {/each}
                    </div>
                {/if}
            </section>
        </div>
    </div>
</div>