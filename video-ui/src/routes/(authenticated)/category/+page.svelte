<script lang="ts">
	import { goto } from "$app/navigation";
  let { data } = $props();
  import {resolve} from "$app/paths";
  
  import type { Category } from "$lib/types/Category.js";
  import { capitalize } from '$lib/utils/TextUtils.js';
  
  let categories: Category[] = $derived(data.categories ?? []);

  let openNewCategorySection = $state(false);

  function handleNewCategorySection() {
    openNewCategorySection = !openNewCategorySection;
    error = '';
  }

  let newCategoryName = $state('');
  let newCategoryImageUrl = $state< string | null>(null)
  let addingNewCategory = $state(false);
  let error = $state('');

  // ---------------------------------------------------------------------
  // Image DropZone
  // ---------------------------------------------------------------------

  // Image dropzone specific states
  let newCategoryImage = $state<File | null>(null);
  let imagePreviewUrl = $state<string | null>(null);
  let isDragging = $state(false);
  let fileInput: HTMLInputElement;

  const MAX_IMAGE_SIZE = 5 * 1024 * 1024; // 5 MB

  function handleImageSelection(file?: File) {
    if (!file) return;

    error = '';

    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      error = 'Please select a JPG, PNG, or WebP image.';
      return;
    }

    if (imagePreviewUrl) {
        URL.revokeObjectURL(imagePreviewUrl);
    }

    newCategoryImage = file;
    imagePreviewUrl = URL.createObjectURL(file);
  }

  function handleFileDrop(event: DragEvent) {
    event.preventDefault();
    isDragging = false;

    const file = event.dataTransfer?.files[0];
    handleImageSelection(file);
  }

  function removeSelectedImage() {
    if (imagePreviewUrl) {
      URL.revokeObjectURL(imagePreviewUrl);
    }

    imagePreviewUrl = null;
    newCategoryImage = null;

    if (fileInput) {
      fileInput.value = '';
    }
  }

  // The image has to be uploaded to R2 and it's returned URL has to be used
  async function uploadCategoryImage(): Promise<string> {
    if (!newCategoryImage) {
        throw new Error('Please select a category image.');
    }

    const formData = new FormData();
    formData.append('image', newCategoryImage);

    const response = await fetch(
        'http://localhost:8000/api/category',
        {
            method: 'POST',
            body: formData
        }
    );

    if (!response.ok) {
        throw new Error('Failed to upload category image.');
    }

    const result: { r2_category_image_key: string } = await response.json();

    if (!result.r2_category_image_key) {
        throw new Error('Image upload did not return an image key.');
    }

    return result.r2_category_image_key;
  }

  // ---------------------------------------------------------------------

  const addNewCategory = async() => {
    if (!newCategoryName.trim()) {
        error = 'Please enter a category name.';
        return;
    }

    if (!newCategoryImage) {
        error = 'Please select a category image.';
        return;
    }

    addingNewCategory = true;
    error = '';

    try {
      // First upload image to R2
      const imageKey = await uploadCategoryImage();

      // Then create category
      const resp = await fetch(`http://localhost:8000/api/category`, {
        method: "POST",
        body: JSON.stringify({
          newCategoryName: newCategoryName.trim(),
          newCategoryImageUrl: imageKey
        }),
        headers: { "Content-Type": "application/json" },
      })

      if (!resp.ok) {throw new Error("Failed to add new category");}
      
      await goto(resolve("/category"));  // refresh the same page
    } catch(err) {
      console.log(err);
      error = err instanceof Error ? err.message : 'Something went wrong.';
    } finally {
      addingNewCategory = false;
    }
  }

  function resetNewCategoryForm() {
      newCategoryName = '';
      newCategoryImageUrl = null; // ?
      error = '';
      openNewCategorySection = false;
      removeSelectedImage();
    }

</script>

<svelte:head>
    <title>Cartoon Categories</title>
    <meta
        name="description"
        content="All cartoon categories."
    />
</svelte:head>

<div class="min-h-screen bg-gray-50">
    <div class="max-w-6xl mx-auto px-5 py-10 sm:px-8">

        <!-- Page Header -->
        <div class="mb-8">

            <div class="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
                <div class="flex flex-col gap-2">
                    <h1 class="text-3xl sm:text-4xl font-bold tracking-tight text-gray-900">
                        Cartoon Categories
                    </h1>
                    <button
                      type="button"
                      onclick={handleNewCategorySection}
                      // class="w-fit p-2 border border-indigo-300 rounded-xl hover:bg-indigo-400 font-bold hover:text-white cursor-pointer"
                      class="inline-flex w-fit items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold
                      text-white shadow-sm transition-colors hover:bg-indigo-700"
                    >
                      {#if openNewCategorySection}                          
                        <span>X</span>
                        Cancel
                      {:else}
                          <span>+</span>
                          New Category
                      {/if}
                  </button>
                </div>

                <!-- <p class="text-sm text-gray-500">
                    {categories.length} {categories.length === 1 ? 'category' : 'categories'} available
                </p> -->
            </div>
        </div>

        {#if openNewCategorySection}
          <div class="mb-5 rounded-xl border border-gray-200 bg-white p-5 sm:p-7 shadow-sm">

            <div class="mb-6">
                <h2 class="text-xl font-bold text-gray-900">
                    Create New Category
                </h2>
                <p class="mt-1 text-sm text-gray-500">
                    Add a new cartoon category with a name and thumbnail image.
                </p>
            </div>

            <div class="grid grid-cols-2 gap-4">

                <!-- Category Name -->
                <div>
                    <label
                        for="category-name"
                        class="mb-2 block text-sm font-semibold text-gray-700"
                    >
                        Category Name
                    </label>

                    <input
                        id="category-name"
                        type="text"
                        bind:value={newCategoryName}
                        placeholder="e.g. Action Cartoons"
                        class="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                    />

                    <p class="mt-1.5 text-xs text-gray-400">
                        Enter a descriptive category name.
                    </p>
                </div>

                <!-- Category Image Dropzone -->
                <div>
                    <label class="mb-2 block text-sm font-semibold text-gray-700">
                        Category Image
                    </label>

                    <label
                        for="category-image-upload"
                        ondragover={(event) => {
                            event.preventDefault();
                            isDragging = true;
                        }}
                        ondragleave={() => isDragging = false}
                        ondrop={handleFileDrop}
                        class="flex min-h-48 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 text-center transition-colors"
                        class:border-indigo-500={isDragging}
                        class:bg-indigo-50={isDragging}
                        class:border-gray-300={!isDragging}
                        class:bg-gray-50={!isDragging}
                    >
                        <input
                            bind:this={fileInput}
                            id="category-image-upload"
                            type="file"
                            accept="image/jpeg,image/png,image/webp"
                            class="sr-only"
                            onchange={(event) => {
                                const input = event.currentTarget as HTMLInputElement;
                                handleImageSelection(input.files?.[0]);
                            }}
                        />

                        {#if imagePreviewUrl}
                            <img
                                src={imagePreviewUrl}
                                alt="Selected category image"
                                class="mb-4 h-36 w-36 rounded-xl border border-gray-200 object-cover shadow-sm"
                            />

                            <p class="text-sm font-semibold text-gray-800">
                                {newCategoryImage?.name}
                            </p>

                            <p class="mt-1 text-xs text-gray-500">
                                {(newCategoryImage!.size / (1024 * 1024)).toFixed(2)} MB
                            </p>

                            <p class="mt-2 text-xs font-medium text-indigo-600">
                                Click to choose another image
                            </p>
                        {:else}
                            <div class="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-indigo-50">
                                <svg
                                    xmlns="http://www.w3.org/2000/svg"
                                    fill="none"
                                    viewBox="0 0 24 24"
                                    stroke-width="1.5"
                                    stroke="currentColor"
                                    class="h-6 w-6 text-indigo-600"
                                >
                                    <path
                                        stroke-linecap="round"
                                        stroke-linejoin="round"
                                        d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-4.5-6-4.5-4.5m0 0L7.5 10.5M12 6v12"
                                    />
                                </svg>
                            </div>

                            <p class="text-sm font-semibold text-gray-700">
                                Drag and drop your image here
                            </p>

                            <p class="mt-1 text-sm text-indigo-600 font-medium">
                                Or click to browse
                            </p>

                            <p class="mt-2 text-xs text-gray-400">
                                JPG, PNG or WebP · Maximum 5 MB
                            </p>
                        {/if}
                    </label>

                    {#if imagePreviewUrl}
                        <button
                            type="button"
                            onclick={removeSelectedImage}
                            class="mt-2 text-sm font-medium text-red-500 hover:text-red-700"
                        >
                            Remove image
                        </button>
                    {/if}
                </div>

                <!-- Error -->
                {#if error}
                    <div class="mt-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-600">
                        {error}
                    </div>
                {/if}
                
            </div>

            <!-- Actions -->
                <div class="mt-5 flex flex-wrap items-center justify-end gap-3 border-t border-gray-100 pt-5">

                    <button
                        type="button"
                        onclick={resetNewCategoryForm}
                        disabled={addingNewCategory}
                        class="rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-600 transition-colors hover:bg-gray-50 disabled:opacity-50"
                    >
                        Cancel
                    </button>

                    <button
                        type="button"
                        onclick={addNewCategory}
                        disabled={addingNewCategory}
                        class="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                        {#if addingNewCategory}
                            <svg
                                class="h-4 w-4 animate-spin"
                                xmlns="http://www.w3.org/2000/svg"
                                fill="none"
                                viewBox="0 0 24 24"
                            >
                                <circle
                                    class="opacity-25"
                                    cx="12"
                                    cy="12"
                                    r="10"
                                    stroke="currentColor"
                                    stroke-width="4"
                                />
                                <path
                                    class="opacity-75"
                                    fill="currentColor"
                                    d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"
                                />
                            </svg>
                            Creating...
                        {:else}
                            Create Category
                        {/if}
                    </button>
                </div>
          </div>
        {/if}

        <p class="text-sm text-gray-500 my-3">
            {categories.length} {categories.length === 1 ? 'category' : 'categories'} available
        </p>

        <!-- Categories Grid -->
        {#if categories.length === 0}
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
                    No categories found
                </h2>

                <p class="mt-1 text-sm text-gray-500">
                    There are no cartoon categories available right now.
                </p>
            </div>
        {:else}
            <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6">
                {#each categories as category (category.id)}
                    <a
                        href={resolve(`/category/${category.id}`)}
                        data-sveltekit-preload-data="hover"
                        class="group block overflow-hidden rounded-xl bg-white border border-gray-200 transition-all duration-200 hover:-translate-y-1 hover:border-indigo-300 hover:shadow-lg"
                    >
                        <!-- Category Image -->
                        <div class="aspect-square overflow-hidden bg-gray-100">
                            {#if category.r2_category_image_key}
                                <img
                                    src={category.r2_category_image_key}
                                    alt={category.name}
                                    loading="lazy"
                                    class="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
                                />
                            {:else}
                                <div class="flex h-full w-full items-center justify-center">
                                    <svg
                                        xmlns="http://www.w3.org/2000/svg"
                                        fill="none"
                                        viewBox="0 0 24 24"
                                        stroke-width="1.5"
                                        stroke="currentColor"
                                        class="h-10 w-10 text-gray-300"
                                    >
                                        <path
                                            stroke-linecap="round"
                                            stroke-linejoin="round"
                                            d="m2.25 15.75 5.159-5.159a2.25 2.25 0 0 1 3.182 0l5.159 5.159m-1.5-1.5 1.409-1.409a2.25 2.25 0 0 1 3.182 0L21.75 12.75"
                                        />
                                        <path
                                            stroke-linecap="round"
                                            stroke-linejoin="round"
                                            d="M3.75 3.75h16.5v16.5H3.75z"
                                        />
                                    </svg>
                                </div>
                            {/if}
                        </div>

                        <!-- Category Name -->
                        <div class="flex min-h-14 items-center justify-center px-3 py-3">
                            <h2 class="text-center text-sm sm:text-base font-semibold text-gray-800 transition-colors group-hover:text-indigo-600">
                                {capitalize(category.name)}
                            </h2>
                        </div>
                    </a>
                {/each}
            </div>
        {/if}
    </div>
</div>
