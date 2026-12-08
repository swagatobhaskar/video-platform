<script lang="ts">
    let {
        id,
        label,
        help,
        placeholder = "Add a keyword...",
        keywords = $bindable<string[]>([]),
    }: {id: string, label: string, help?: string, placeholder?: string, keywords: string[];} = $props();

    let entry = $state('');

    function add() {
        const value = entry.trim();
        if (!value) return;

        const exists = keywords.some(k => k.toLowerCase() === value.toLowerCase());
        if (!exists) keywords.push(value);
        entry = '';
    }

    function remove(index: number) {
        keywords.splice(index, 1);
    }
</script>

<div class="space-y-3">
    <div class="space-y-1">
        <label
            for={id}
            class="block text-sm font-semibold tracking-wide text-gray-800"
        >
            {label}
        </label>
        
        {#if help}
            <p id="{id}-help" class="text-sm text-gray-600">{help}</p>
        {/if}
    </div>

    <div class="flex items-stretch gap-2">
        <input
            {id}
            type="text"
            bind:value={entry}
            {placeholder}
            aria-describedby={help ? `${id}-help` : undefined}
            onkeydown={(e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    add();
                }
            }}
            class="min-w-0 flex-1 rounded-md border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900
                placeholder:text-gray-400 outline-none transition-colors focus:border-gray-500 focus:ring-2 focus:ring-gray-100"
        />
        <button
            type="button"
            onclick={add}
            disabled={!entry.trim()}
            class="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white transition-colors
                hover:bg-gray-700 disabled:cursor-not-allowed disabled:opacity-40"
        >
            Add
        </button>
    </div>

    <div class="flex min-h-12 flex-wrap items-center gap-2 rounded-md border border-gray-200 bg-gray-50 p-3">
        {#if keywords.length === 0}
            <span class="text-sm text-gray-400">
                No keywords added yet
            </span>
        {:else}
            {#each keywords as keyword, i (keyword)}
                <div class="inline-flex items-center gap-2 rounded border border-gray-200 bg-white px-2.5 py-1 text-sm text-gray-700">
                    <span>{keyword}</span>
                    <button
                        type="button"
                        onclick={() => remove(i)}
                        aria-label="Remove {keyword}"
                        class="text-gray-400 transition-colors hover:text-red-600"
                    >
                        <span aria-hidden="true">&times;</span>
                    </button>
                </div>
            {/each}
        {/if}
    </div>
</div>
