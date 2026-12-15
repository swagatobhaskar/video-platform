<script lang="ts">
    let { videoId, initialData } = $props();

    import { onMount, untrack, onDestroy } from 'svelte';  // onMount is for fetching Category, Series, Language, etc.
    import { goto } from '$app/navigation';
    import { resolve } from '$app/paths';

    import KeywordInput from './KeywordInput.svelte';

    import { MetadataFormController } from "$lib/controllers/metadataFormController.svelte";

    const formController = MetadataFormController();

    type Category = { id: string; name: string; };

    type Series = { id: string; name: string; };

    let categories = $state<Category[]>([]);
    let seriesList = $state<Series[]>([]);

    let loading = $state(true);
    let error = $state('');

    // snapshot helper function so the comparison with lastSavedSnapshot always uses the same shape
    function buildSnapshot(): string {
        // publication_status is display-only; only the publish endpoint changes it.
        // eslint-disable-next-line @typescript-eslint/no-unused-vars
        const { publication_status, ...autosaveFields } = formController.formData;
        return JSON.stringify({
            ...autosaveFields,
            category_id: autosaveFields.category_id || null,    // normalize the value before saving if your dropdown can produce an empty string
        });
    }

    let lastSavedSnapshot = buildSnapshot();

    onMount(async () => {
        void checkReadiness();

        try {
            const [categoriesResponse, seriesResponse] = await Promise.all([
                fetch('/api/category'),
                fetch('/api/series'),
            ]);

            if (!categoriesResponse.ok || !seriesResponse.ok) {
                throw new Error('Failed to fetch dropdown data');
            }

            const [categoriesData, seriesData] = await Promise.all([
                categoriesResponse.json(),
                seriesResponse.json()
            ]);

            categories = categoriesData;
            seriesList = seriesData;
        } catch (err) {
            console.error('Error loading dropdown data:', err);
            error = 'Could not load form options. Please try again.';
        } finally {
            loading = false;
        }
    });
    
    let activeTab = $state("video");
    
    // One-time initialisation: the parent recreates this component via
    // {#key data.videoId}, so later changes to `initialData` are intentionally ignored.
    formController.populate(untrack(() => initialData));

    // you can use  `svelte-ignore state_referenced_locally` to suppress the warning
    // However, I used untrack to read initialData inside a closure
    // formController.populate(initialData); // This reference only captures the initial value of `initialData`. Did you mean to reference it inside a closure instead?

    // let lastSavedSnapshot = JSON.stringify(formController.formData);

    let saveStatus = $state<"idle" | "saving" | "saved" | "error">("idle");

    // Plain variables: these don't need to trigger Svelte effects.
    
    let saveVersion = 0;
    let debounceTimer: ReturnType<typeof setTimeout> | undefined;

    // let publishErrors = $state<Record<string, string[]> | null>(null); // null = unknown yet
    let canPublish = $state(false);
    let publishing = $state(false);
    let publishMessage = $state('');

    const isDraft = $derived(formController.formData.publication_status === 'draft');
    const readyToPublish = $derived(
        // isDraft && publishErrors !== null && Object.keys(publishErrors).length === 0
        isDraft && canPublish
    );

    let readinessRequest = 0; // ignore out-of-order responses

    async function checkReadiness() {
        if (!videoId) return;
        const request = ++readinessRequest;
        try {
            const resp = await fetch(`/api/video/${videoId}/publish-readiness`);
            if (!resp.ok) throw new Error('readiness check failed');
            const data = await resp.json();
            if (request !== readinessRequest) return;
            // if (request === readinessRequest) publishErrors = data.errors;
            canPublish = data.can_publish;
            // publishErrors = data.errors ?? null;
        } catch (err) {
            // if (request === readinessRequest) publishErrors = null; // unknown, so hide the button
            if (request === readinessRequest) {
                canPublish = false;
                // publishErrors = null;
            }

            console.error('Readiness check failed:', err);
        }
    }

    async function save(currentVideoId: string, snapshot: string) {
        // Nothing changed since the last successful save.
        if (snapshot === lastSavedSnapshot) {
            saveStatus = "saved";
            return;
        }

        const version = ++saveVersion;
        saveStatus = "saving";

        try {
            const resp = await fetch(`/api/video/${currentVideoId}/autosave-formdata`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: snapshot,
            });

            if (!resp.ok) throw new Error("Save failed");

            // Only the latest save may update the UI state.
            if (version !== saveVersion) return;

            lastSavedSnapshot = snapshot;
            saveStatus = "saved";
            void checkReadiness();
        } catch (err) {
            if (version !== saveVersion) return;
            saveStatus = "error";
            console.error(err);
        }
    }

    function saveNow() {
        if (!videoId) return;

        clearTimeout(debounceTimer); // cancel any pending autosave
        void save(videoId, buildSnapshot());
    }

    // Debounced autosave.
    $effect(() => {
        if (!videoId) return;

        const currentVideoId = videoId;

        // Read formData here (top level of the effect) so it stays tracked.
        const snapshot = buildSnapshot(); // still tracked: it reads formData synchronously

        // Don't save unchanged data
        if (snapshot === lastSavedSnapshot) return;

        debounceTimer = setTimeout(() => save(currentVideoId, snapshot), 800);
        return () => clearTimeout(debounceTimer);
    });

    // Edits are lost if the form is destroyed within 800 ms
    // The debounce effect’s cleanup runs clearTimeout when the component is destroyed.
    // If the user types and the form unmounts before the timer fires (for example {#key data.videoId} recreating it,
    // or in-app navigation), the last edit is silently dropped. Flush it on destroy:
    onDestroy(() => {
        if (!videoId) return;
        const snapshot = buildSnapshot();
        if (snapshot === lastSavedSnapshot) return;

        // Fire-and-forget: the SPA stays alive after navigation, so this completes.
        void fetch(`/api/video/${videoId}/autosave-formdata`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: snapshot,
        });
    });

    async function publish() {
        if (!videoId || publishing) return;
        publishing = true;
        publishMessage = '';
        clearTimeout(debounceTimer);

        try {
            await save(videoId, buildSnapshot());
            if (saveStatus === 'error') {
                publishMessage = 'Could not save your latest changes.';
                return;
            }

            const resp = await fetch(`/api/video/${videoId}/publish`, { method: 'PATCH' });

            if (resp.status === 400) {
                // const body = await resp.json();
                // publishErrors = body.errors ?? null; // button disappears, state corrected
                publishMessage = 'This video is not ready to publish yet.';
                return;
            }
            if (!resp.ok) throw new Error('Publish failed');

            formController.formData.publication_status = 'published';
            // Navigate to video view page
            await goto(resolve(`/video/${videoId}`));
        } catch (err) {
            console.error(err);
            publishMessage = 'Publishing failed. Please try again.';
        } finally {
            publishing = false;
        }
    }

</script>

<!-- Thumbnail and video uploads happen outside this form, so also re-check when the user returns to the tab -->
<svelte:window onfocus={checkReadiness} />


<div class="mx-auto w-full max-w-5xl p-2 lg:py-8 lg:px-10">

    <!-- Header / Publication Status -->
    <div class="mb-4 lg:mb-7 flex flex-wrap items-center justify-between gap-2 lg:gap-4">

        <div class="flex items-center gap-3">
            {#if isDraft}
                <span class="rounded bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-800">
                    Draft
                </span>
            {:else}
                <span class="rounded bg-green-100 px-2.5 py-1 text-xs font-medium text-green-800">
                    Published
                </span>
            {/if}

            {#if readyToPublish}
                <span class="text-sm text-green-700">
                    Ready to publish
                </span>
            {/if}
        </div>

        <div class="flex items-center gap-4">

            {#if readyToPublish}
                <button
                    type="button"
                    onclick={publish}
                    disabled={publishing || saveStatus === "saving"}
                    class="rounded-md bg-green-600 px-4 py-2 text-sm font-medium
                        text-white transition-colors hover:bg-green-700
                        disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {publishing ? "Publishing..." : "Publish"}
                </button>
            {/if}

        </div>
    </div>

    <!-- Publish Error -->
    {#if publishMessage}
        <div
            class="mb-6 rounded-md border border-red-200 bg-red-50 px-4 py-3
                text-sm text-red-700"
            role="alert"
        >
            {publishMessage}
        </div>
    {/if}

    <!-- Main Form Container -->
    <div class="w-full overflow-hidden rounded-lg border border-gray-200 bg-white">

        <!-- Navigation Tabs -->
        <div class="border-b border-gray-200 px-4 sm:px-6">
            <div class="flex gap-0 sm:gap-8">

                <button
                    type="button"
                    onclick={() => activeTab = "video"}
                    aria-current={activeTab === "video" ? "page" : undefined}
                    class={`flex-1 sm:flex-none text-center border-b-2 py-3 md:py-4 text-sm font-medium transition-colors ${
                        activeTab === "video"
                            ? "border-blue-600 text-blue-700"
                            : "border-transparent text-gray-500 hover:text-gray-800"
                    }`}
                >
                    Video Details
                </button>

                <button
                    type="button"
                    onclick={() => activeTab = "seo"}
                    aria-current={activeTab === "seo" ? "page" : undefined}
                    class={`flex-1 sm:flex-none text-center border-b-2 py-3 md:py-4 text-sm font-medium transition-colors ${
                        activeTab === "seo"
                            ? "border-blue-600 text-blue-700"
                            : "border-transparent text-gray-500 hover:text-gray-800"
                    }`}
                >
                    SEO Settings
                </button>

            </div>
        </div>

        <!-- Form Content -->
        <div class="space-y-7 p-6 sm:p-8">

            {#if activeTab === "video"}

                <!-- Loading / Error -->
                {#if loading}
                    <p class="text-sm text-gray-500">
                        Loading form options...
                    </p>
                {:else if error}
                    <div class="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                        {error}
                    </div>
                {/if}

                <!-- Video Title -->
                <div class="space-y-2">
                    <label
                        for="title"
                        class="block text-sm font-medium text-gray-700"
                    >
                        Video Title <span class="text-red-600">*</span>
                    </label>

                    <input
                        id="title"
                        type="text"
                        name="title"
                        placeholder="Enter the video title"
                        required
                        aria-describedby="title-help"
                        bind:value={formController.formData.title}
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    />

                    <p id="title-help" class="text-sm text-gray-500">
                        Enter a clear, descriptive title for your video.
                    </p>
                </div>

                <!-- Video Description -->
                <div class="space-y-2">
                    <div class="flex items-center justify-between">
                        <label
                            for="description"
                            class="block text-sm font-medium text-gray-700"
                        >
                            Description <span class="text-red-600">*</span>
                        </label>

                        <span class="text-xs tabular-nums text-gray-400">
                            {formController.formData.description?.length ?? 0}/400
                        </span>
                    </div>

                    <textarea
                        id="description"
                        name="description"
                        placeholder="Tell viewers about your video..."
                        bind:value={formController.formData.description}
                        maxlength="400"
                        required
                        rows="5"
                        class="block w-full resize-y rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    ></textarea>
                </div>

                <!-- Video Category -->
                <div class="space-y-2">
                    <label
                        for="category"
                        class="block text-sm font-medium text-gray-700"
                    >
                        Category <span class="text-red-600">*</span>
                    </label>

                    <select
                        id="category"
                        name="category"
                        bind:value={formController.formData.category_id}
                        required
                        disabled={loading || !!error}
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100
                            disabled:cursor-not-allowed disabled:bg-gray-100"
                    >
                        <option value="">Select a category</option>

                        {#each categories as category (category.id)}
                            <option value={category.id}>
                                {category.name}
                            </option>
                        {/each}
                    </select>
                </div>

                <!-- Language -->
                <div class="space-y-2">
                    <label
                        for="language"
                        class="block text-sm font-medium text-gray-700"
                    >
                        Language <span class="text-red-600">*</span>
                    </label>

                    <select
                        id="language"
                        name="language"
                        bind:value={formController.formData.language}
                        required
                        aria-describedby="language-help"
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    >
                        <option value="">Select a language</option>
                        <option value="hindi">Hindi</option>
                        <option value="bengali">Bengali</option>
                    </select>

                    <p id="language-help" class="text-sm text-gray-500">
                        Language of the video for viewers. Available options are Hindi and Bengali. Default is Bengali.
                    </p>
                </div>

                <!-- Video Series -->
                <div class="space-y-2">
                    <label
                        for="series"
                        class="block text-sm font-medium text-gray-700"
                    >
                        Series <span class="font-normal text-gray-400">(Optional)</span>
                    </label>

                    <select
                        id="series"
                        name="series"
                        bind:value={formController.formData.series_id}
                        disabled={loading || !!error}
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100
                            disabled:cursor-not-allowed disabled:bg-gray-100"
                    >
                        <option value="">Select a series</option>

                        {#each seriesList as series (series.id)}
                            <option value={series.id}>
                                {series.name}
                            </option>
                        {/each}
                    </select>
                </div>

                <!-- Episode Number -->
                {#if formController.formData.series_id}
                    <div class="space-y-2">
                        <label
                            for="episode-number"
                            class="block text-sm font-medium text-gray-700"
                        >
                            Episode Number
                        </label>

                        <p id="episode-number-help" class="text-sm text-gray-500">
                            Required when the video is part of a series.
                        </p>

                        <select
                            id="episode-number"
                            name="episode-number"
                            bind:value={formController.formData.episode_number}
                            aria-describedby="episode-number-help"
                            class="block w-full rounded-md border border-gray-300
                                bg-white px-3 py-2.5 text-sm text-gray-900
                                focus:border-blue-500 focus:outline-none
                                focus:ring-2 focus:ring-blue-100"
                        >
                            <option value="">Select episode number</option>
                            <!-- {#each Array.from({ length: 4 }, (_, i) => i + 1) as episode}
                                <option value={episode}>{episode}</option>
                            {/each} -->
                            <option value="1">1</option>
                            <option value="2">2</option>
                            <option value="3">3</option>
                            <option value="4">4</option>
                            <option value="5">5</option>
                            <option value="6">6</option>
                            <option value="7">7</option>
                            <option value="8">8</option>
                        </select>
                    </div>
                {/if}

                <!-- Transcript Code -->
                <div class="space-y-2">
                    <label
                        for="transcript-code"
                        class="block text-sm font-medium text-gray-700"
                    >
                        Transcript Language
                    </label>

                    <p id="transcript-code-help" class="text-sm text-gray-500">
                        Language of the transcript. Available options are Hindi (Hi) and Bengali (Bn). Default is Bengali.
                    </p>

                    <select
                        id="transcript-code"
                        name="transcript-code"
                        bind:value={formController.formData.transcript_code}
                        aria-describedby="transcript-code-help"
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    >
                        <option value="">Select a language code</option>
                        <option value="hindi">Hi</option>
                        <option value="bengali">Bn</option>
                    </select>
                </div>

                <!-- Video Transcript -->
                <div class="space-y-2">
                    <div class="flex items-center justify-between">
                        <label
                            for="transcript"
                            class="block text-sm font-medium text-gray-700"
                        >
                            Transcript
                        </label>

                        <span class="text-xs tabular-nums text-gray-400">
                            {formController.formData.transcript?.length ?? 0} characters
                        </span>
                    </div>

                    <p id="transcript-help" class="text-sm text-gray-500">
                        Copy and paste the entire video transcript here.
                    </p>

                    <textarea
                        id="transcript"
                        name="transcript"
                        placeholder="Add the video transcript here..."
                        bind:value={formController.formData.transcript}
                        aria-describedby="transcript-help"
                        rows="7"
                        class="block w-full resize-y rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    ></textarea>
                </div>

            {:else if activeTab === "seo"}

                <!-- Focus Keywords -->
                <KeywordInput
                    id="focusKeywords"
                    label="Focus Keywords"
                    help="Add 2–3 primary keywords for this video. Include them naturally in the title, meta title, description, meta description, thumbnail alt text, and transcript."
                    bind:keywords={formController.formData.focus_keywords}
                />

                <!-- Secondary Keywords -->
                <KeywordInput
                    id="secondaryKeywords"
                    label="Secondary Keywords (Optional)"
                    help="Add 1–2 related or long-tail keywords. Include them naturally in the description, meta description, and transcript."
                    bind:keywords={formController.formData.secondary_keywords}
                />

                <!-- Search Intent -->
                <div class="space-y-2">
                    <label
                        for="search-intent"
                        class="block text-sm font-medium text-gray-700"
                    >
                        Search Intent <span class="text-red-600">*</span>
                    </label>

                    <p id="search-intent-help" class="text-sm text-gray-500">
                        Enter the search query a user is likely to use on Google.
                    </p>

                    <input
                        id="search-intent"
                        type="text"
                        name="search-intent"
                        placeholder="Enter probable search intent"
                        required
                        aria-describedby="search-intent-help"
                        bind:value={formController.formData.search_intent}
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    />
                </div>

                <!-- Meta Title -->
                <div class="space-y-2">
                    <label
                        for="meta-title"
                        class="block text-sm font-medium text-gray-700"
                    >
                        SEO Meta Title <span class="text-red-600">*</span>
                    </label>

                    <p id="meta-title-help" class="text-sm text-gray-500">
                        This appears as the title in Google search results. It can be the same as the video title. Include your focus keywords naturally.
                    </p>

                    <input
                        id="meta-title"
                        type="text"
                        name="meta-title"
                        placeholder="Enter video meta title"
                        required
                        aria-describedby="meta-title-help"
                        bind:value={formController.formData.meta_title}
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    />
                </div>

                <!-- Meta Description -->
                <div class="space-y-2">
                    <div class="flex items-center justify-between">
                        <label
                            for="meta-description"
                            class="block text-sm font-medium text-gray-700"
                        >
                            SEO Meta Description <span class="text-red-600">*</span>
                        </label>

                        <span class="text-xs tabular-nums text-gray-400">
                            {formController.formData.meta_description?.length ?? 0}/400
                        </span>
                    </div>

                    <p id="meta-description-help" class="text-sm text-gray-500">
                        This appears as the description in Google search results. You can use the video description here, but include your focus keywords naturally.
                    </p>

                    <textarea
                        id="meta-description"
                        name="meta-description"
                        placeholder="Enter video meta description"
                        bind:value={formController.formData.meta_description}
                        maxlength="400"
                        required
                        aria-describedby="meta-description-help"
                        rows="5"
                        class="block w-full resize-y rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    ></textarea>
                </div>

                <!-- Thumbnail Alt Text -->
                <div class="space-y-2">
                    <label
                        for="thumbnail-alt-text"
                        class="block text-sm font-medium text-gray-700"
                    >
                        Thumbnail Alt Text <span class="text-red-600">*</span>
                    </label>

                    <p id="thumbnail-alt-text-help" class="text-sm text-gray-500">
                        Describe what the thumbnail represents or what the video covers. Include the main topic or keyword when relevant.
                        For example: "Learn Bengali for beginners - video thumbnail".
                    </p>

                    <input
                        id="thumbnail-alt-text"
                        type="text"
                        name="thumbnail-alt-text"
                        placeholder="Enter alternative text for thumbnail"
                        aria-describedby="thumbnail-alt-text-help"
                        required
                        bind:value={formController.formData.thumbnail_alt_text}
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    />
                </div>

                <!-- SEO Summary English -->
                <div class="space-y-2">
                    <label
                        for="seo-summary-en"
                        class="block text-sm font-medium text-gray-700"
                    >
                        SEO Summary (English) <span class="text-red-600">*</span>
                    </label>

                    <p id="seo-summary-en-help" class="text-sm text-gray-500">
                        Provide an English summary of the entire Hindi/Bengali video. This helps improve discoverability among English-language audiences. Include the main topic or keyword when relevant.
                    </p>

                    <input
                        id="seo-summary-en"
                        type="text"
                        name="seo-summary-en"
                        placeholder="Enter an English summary of the video"
                        required
                        aria-describedby="seo-summary-en-help"
                        bind:value={formController.formData.seo_summary_en}
                        class="block w-full rounded-md border border-gray-300
                            bg-white px-3 py-2.5 text-sm text-gray-900
                            placeholder:text-gray-400
                            focus:border-blue-500 focus:outline-none
                            focus:ring-2 focus:ring-blue-100"
                    />
                </div>

            {/if}

        </div>

        <!-- Form Footer -->
        <div class="flex flex-wrap items-center justify-between gap-4
            border-t border-gray-200 bg-gray-50 px-6 py-4">

            <span
                class="text-sm text-gray-500"
                aria-live="polite"
            >
                {#if saveStatus === "saving"}
                    Saving changes...
                {:else if saveStatus === "saved"}
                    All changes saved
                {:else if saveStatus === "error"}
                    Unable to save changes
                {:else}
                    Changes are saved automatically when applicable.
                {/if}
            </span>

            <button
                type="button"
                disabled={saveStatus === "saving"}
                onclick={saveNow}
                class="rounded-md bg-blue-600 px-6 py-2.5 text-sm font-medium
                    text-white transition-colors hover:bg-blue-700
                    disabled:cursor-not-allowed disabled:opacity-50"
            >
                {saveStatus === "saving" ? "Saving..." : "Save Changes"}
            </button>

        </div>

    </div>
</div>
