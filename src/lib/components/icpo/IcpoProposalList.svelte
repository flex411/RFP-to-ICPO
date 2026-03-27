<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import { icpoGetProposals } from '$lib/apis/icpo';

	export let initialStatus: string | undefined = undefined;

	const dispatch = createEventDispatcher();
	let proposals: any[] = [];
	let loading = true;
	let filterStatus = initialStatus || '';

	const statusColors: Record<string, string> = {
		draft: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
		sent_to_client: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
		awarded: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
		lost: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
		no_go: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300',
	};

	async function loadProposals() {
		loading = true;
		try {
			proposals = await icpoGetProposals(filterStatus || undefined);
		} catch (e) {
			console.error('Failed to load proposals:', e);
		}
		loading = false;
	}

	onMount(loadProposals);

	function nav(view: string, params: Record<string, any> = {}) {
		dispatch('navigate', { view, params });
	}

	function handleFilterChange() {
		loadProposals();
	}
</script>

<div class="p-8 max-w-6xl mx-auto">
	<div class="flex items-center justify-between mb-6">
		<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100">Proposals</h1>
		<button on:click={() => nav('proposal-new')}
			class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
			+ New Proposal
		</button>
	</div>

	<div class="mb-4">
		<select bind:value={filterStatus} on:change={handleFilterChange}
			class="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm">
			<option value="">All Statuses</option>
			<option value="draft">Draft</option>
			<option value="sent_to_client">Sent to Client</option>
			<option value="awarded">Awarded</option>
			<option value="lost">Lost</option>
			<option value="no_go">No Go</option>
		</select>
	</div>

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else if proposals.length === 0}
		<div class="text-center py-12 text-gray-500 dark:text-gray-400">
			<p class="text-lg">No proposals found</p>
			<button on:click={() => nav('proposal-new')}
				class="mt-4 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
				Create your first proposal
			</button>
		</div>
	{:else}
		<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
			<table class="w-full">
				<thead class="bg-gray-50 dark:bg-gray-850">
					<tr>
						<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Title</th>
						<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Client</th>
						<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Lead Office</th>
						<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Status</th>
						<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Updated</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-100 dark:divide-gray-700">
					{#each proposals as proposal}
						<tr class="hover:bg-gray-50 dark:hover:bg-gray-850 cursor-pointer transition"
							on:click={() => nav('proposal-detail', { id: proposal.id })}>
							<td class="px-4 py-3">
								<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{proposal.title}</p>
								{#if proposal.project_name}
									<p class="text-xs text-gray-500 dark:text-gray-400">{proposal.project_name}</p>
								{/if}
							</td>
							<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-300">{proposal.client_name || '—'}</td>
							<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-300">{proposal.lead_office?.name || '—'}</td>
							<td class="px-4 py-3">
								<span class="inline-flex px-2 py-1 text-xs font-medium rounded-full {statusColors[proposal.status] || 'bg-gray-100 text-gray-800'}">
									{proposal.status.replace(/_/g, ' ')}
								</span>
							</td>
							<td class="px-4 py-3 text-sm text-gray-500 dark:text-gray-400">
								{proposal.updated_at ? new Date(proposal.updated_at).toLocaleDateString() : '—'}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{/if}
</div>
