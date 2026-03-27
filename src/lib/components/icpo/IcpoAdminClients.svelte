<script lang="ts">
	import { onMount } from 'svelte';
	import { icpoGetClients, icpoCreateClient, icpoDeleteClient } from '$lib/apis/icpo';

	let clients: any[] = [];
	let loading = true;
	let newName = '';

	async function load() {
		loading = true;
		try { clients = await icpoGetClients(); } catch (e) { console.error(e); }
		loading = false;
	}

	onMount(load);

	async function handleCreate() {
		if (!newName.trim()) return;
		try {
			await icpoCreateClient(newName.trim());
			newName = '';
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}

	async function handleDelete(id: number) {
		if (!confirm('Delete this client?')) return;
		try {
			await icpoDeleteClient(id);
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}
</script>

<div class="p-8 max-w-4xl mx-auto">
	<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100 mb-6">Clients</h1>

	<div class="flex gap-3 mb-6">
		<input type="text" bind:value={newName} placeholder="New client name..."
			on:keydown={(e) => { if (e.key === 'Enter') handleCreate(); }}
			class="flex-1 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
		<button on:click={handleCreate}
			class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
			Add Client
		</button>
	</div>

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else}
		<div class="space-y-2">
			{#each clients as client}
				<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700 flex items-center justify-between">
					<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{client.name}</p>
					<button on:click={() => handleDelete(client.id)} class="text-xs text-red-500 hover:underline">Delete</button>
				</div>
			{/each}
		</div>
	{/if}
</div>
