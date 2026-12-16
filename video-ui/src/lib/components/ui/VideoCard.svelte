<script lang="ts">
    import { resolve } from "$app/paths";

    let { video } = $props();

    const options: Intl.DateTimeFormatOptions = {
        // weekday: "long",
        year: "numeric",
        month: "long",
        day: "numeric",
    };

    const formatDate = (dateString: string) => {
        const date = new Date(dateString);
        if (isNaN(date.getTime())) return "Invalid Date";
        // return date.toLocaleDateString("en-IN", options);
        return new Intl.DateTimeFormat("en-IN", options).format(date);
    };

    const duration = $derived.by(() => {
		const s = video.duration_seconds;
		if (s == null) return null;
		const h = Math.floor(s / 3600);
		const m = Math.floor((s % 3600) / 60);
		const sec = String(Math.floor(s % 60)).padStart(2, '0');
		return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m} min ${sec} sec`;
	});
</script>

<a
    href={resolve(`/video/${video.id}`)}
    class="block w-full md:w-90 border border-gray-300 rounded-md shadow-md overflow-hidden bg-white
    transition hover:shadow-xl hover:-translate-y-1 cursor-pointer"
>
    <!-- Video Thumbnail -->
    <div class="h-52 w-full overflow-hidden">
        <img 
            src={video.thumbnail_key}
            alt="thumbnail"
            class="w-full h-full object-cover"
        />
    </div>

    <!-- Content -->
    <div class="p-4 flex flex-col gap-1">
        <!-- Title -->
        <h2 class="text-lg font-sans font-semibold leading-snug text-black tracking-wide">
            {video.title}
        </h2>

        <!-- Category -->
        <p class="text-sm text-gray-600 font-medium">
            {video.category?.name}
        </p>

        <!-- Meta -->
        <div class="flex justify-between text-sm text-gray-500 pt-1">
            <span>Uploaded: {formatDate(video.published_at)}</span>
            <span>{video.view_count} views</span>
        </div>

        <div class="flex justify-between text-sm text-gray-500 pt-1">
            <span>{duration}</span>
        </div>
    </div>
</a>