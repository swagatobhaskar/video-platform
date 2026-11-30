<script lang="ts">
    import { resolve } from "$app/paths";
    import { goto } from "$app/navigation";
    import { user, authReady } from '$lib/user';

    let { children } = $props();

    $effect(() => {
		if ($authReady && !$user) {
			goto(resolve('/auth/login'));
		}
	});
</script>


{#if $user}
	{@render children()}
{:else}
	<p>Loading…</p>
{/if}
