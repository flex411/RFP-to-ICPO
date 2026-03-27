<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import { icpoGetDashboard } from '$lib/apis/icpo';

	const dispatch = createEventDispatcher();
	let stats: any = null;
	let loading = true;

	onMount(async () => {
		try {
			stats = await icpoGetDashboard();
		} catch (e) {
			console.error('Dashboard load failed:', e);
		}
		loading = false;
	});

	function nav(view: string, params: Record<string, any> = {}) {
		dispatch('navigate', { view, params });
	}
</script>

<div class="p-8 max-w-6xl mx-auto">
	<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100 mb-6">Dashboard</h1>

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else if stats}
		<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
			<button on:click={() => nav('proposals')}
				class="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-200 dark:border-gray-700 hover:shadow-md transition text-left">
				<p class="text-sm text-gray-500 dark:text-gray-400">Total Proposals</p>
				<p class="text-3xl font-bold text-gray-800 dark:text-gray-100 mt-1">{stats.proposal_count}</p>
			</button>
			<button on:click={() => nav('proposals', { status: 'draft' })}
				class="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-200 dark:border-gray-700 hover:shadow-md transition text-left">
				<p class="text-sm text-gray-500 dark:text-gray-400">Drafts</p>
				<p class="text-3xl font-bold text-yellow-600 dark:text-yellow-400 mt-1">{stats.draft_count}</p>
			</button>
			<button on:click={() => nav('proposals', { status: 'sent_to_client' })}
				class="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-200 dark:border-gray-700 hover:shadow-md transition text-left">
				<p class="text-sm text-gray-500 dark:text-gray-400">Sent to Client</p>
				<p class="text-3xl font-bold text-blue-600 dark:text-blue-400 mt-1">{stats.sent_count}</p>
			</button>
			<button on:click={() => nav('proposals', { status: 'awarded' })}
				class="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-200 dark:border-gray-700 hover:shadow-md transition text-left">
				<p class="text-sm text-gray-500 dark:text-gray-400">Awarded</p>
				<p class="text-3xl font-bold text-green-600 dark:text-green-400 mt-1">{stats.awarded_count}</p>
			</button>
		</div>

		<div class="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-200 dark:border-gray-700 mb-4">
			<p class="text-sm text-gray-500 dark:text-gray-400">Pending Discipline Sections</p>
			<p class="text-2xl font-bold text-orange-600 dark:text-orange-400 mt-1">{stats.pending_sections}</p>
			<p class="text-xs text-gray-400 dark:text-gray-500 mt-1">Sections awaiting submission from contributors</p>
		</div>

		<div class="flex gap-3">
			<button on:click={() => nav('proposal-new')}
				class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
				+ New Proposal
			</button>
			<button on:click={() => nav('proposals')}
				class="px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 rounded-lg text-sm font-medium transition">
				View All Proposals
			</button>
		</div>
	{/if}
</div>
