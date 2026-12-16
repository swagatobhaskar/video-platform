<script lang="ts">
    let { data } = $props();
    import VideoCard from "$lib/components/ui/VideoCard.svelte";
    // import {resolve} from "$app/paths";
</script>

<svelte:head>
    <title>Cartoon Dikhao | Cartoons for kids</title>
    <meta name="description" content="Cartoon for kids." />
</svelte:head>

<!-- Categories Buttons -->
<!-- <section id="category-buttons" class="w-full md:w-1/6 h-10 ml-auto mr-5 my-2">
    <div class="flex flex-row items-center gap-2 text-white font-medium py-1">
        <a href={resolve("#")} class="flex-1 text-center py-2 px-3 bg-mauve-400/90 hover:bg-mauve-500 rounded-sm">Hindi</a>
        <a href={resolve("#")} class="flex-1 text-center py-2 px-3 bg-mauve-400/90 hover:bg-mauve-500 rounded-sm">Bengali</a>
        <a href={resolve("#")} class="flex-1 text-center py-2 px-3 bg-mauve-400/90 hover:bg-mauve-500 rounded-sm">All</a>
    </div>
</section> -->

<section id="video-list" class="p-4 md:p-10 grid grid-cols-1 md:grid-cols-5 gap-4 md:gap-8">
    {#each data.videos as video (video.id)}
        <VideoCard video={video} />
    {/each}
</section>
