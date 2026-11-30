<script lang="ts">
    let { data } = $props();
    import { capitalize } from '$lib/utils/TextUtils.js';
    // import { formatDate } from '$lib/utils/DateUtils.js';
	import type { Series } from '$lib/types/Series.js';
    let series: Series = $derived(data.series);
</script>

<div class="w-1/3 mx-auto">
    <h2 class="my-5 text-3xl font-semibold">Videos in {capitalize(series.name)} series</h2>
    {#if series.seriesVideos.length === 0}
        <p class="text-gray-600 text-xl">No video</p>
    {:else}
        {#each series.seriesVideos as video (video.id)}
            <div class="p-2 border border-gray-300 rounded-md flex flex-row space-x-5">
                <img
                    src={video.thumbnail_key}
                    alt=""
                    loading="lazy"
                    class="w-50 object-cover"
                />
                <h2 class="text-md font-semibold">{capitalize(video.title)}</h2>
            </div>
        {/each}
    {/if}
</div>