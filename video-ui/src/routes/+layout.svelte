<script lang="ts">
	import './layout.css';

	import { onMount } from "svelte";
	import { loadUser } from '$lib/auth';

	import favicon from '$lib/assets/favicon.svg';
	import Header from '$lib/components/layout/header.svelte';

	let { children } = $props();

	onMount(loadUser);
</script>

<svelte:head><link rel="icon" href={favicon} /></svelte:head>

<Header />

{@render children()}
