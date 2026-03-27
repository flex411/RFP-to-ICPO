<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import { icpoGetIcpos, icpoGenerateIcpos, icpoGetProposal } from '$lib/apis/icpo';

	export let proposalId: number;
	const dispatch = createEventDispatcher();

	let proposal: any = null;
	let icpos: any[] = [];
	let loading = true;

	async function load() {
		loading = true;
		try {
			[proposal, icpos] = await Promise.all([
				icpoGetProposal(proposalId),
				icpoGetIcpos(proposalId),
			]);
		} catch (e) {
			console.error('Failed to load:', e);
		}
		loading = false;
	}

	onMount(load);

	function nav(view: string, params: Record<string, any> = {}) {
		dispatch('navigate', { view, params });
	}

	async function handleGenerate() {
		if (!confirm('Generate ICPOs for all sub-office discipline sections?')) return;
		try {
			await icpoGenerateIcpos(proposalId);
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}

	function formatFee(n: number) {
		return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);
	}
</script>

<div class="p-8 max-w-5xl mx-auto">
	<button on:click={() => nav('proposal-detail', { id: proposalId })}
		class="text-sm text-blue-600 dark:text-blue-400 hover:underline mb-4 inline-block">
		← Back to Proposal
	</button>

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else}
		<div class="flex items-center justify-between mb-6">
			<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100">ICPOs — {proposal?.title || ''}</h1>
			{#if icpos.length === 0}
				<button on:click={handleGenerate}
					class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
					Generate ICPOs
				</button>
			{/if}
		</div>

		{#if icpos.length > 0}
			<div class="space-y-3">
				{#each icpos as icpo}
					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700 flex items-center justify-between">
						<div>
							<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{icpo.sub_office?.name || 'Unknown Office'}</p>
							<p class="text-xs text-gray-500 dark:text-gray-400">{formatFee(icpo.fee_amount)} · {icpo.status}</p>
							{#if icpo.signed_by}
								<p class="text-xs text-green-600 dark:text-green-400 mt-1">Signed by {icpo.signed_by} on {new Date(icpo.signed_at).toLocaleDateString()}</p>
							{/if}
						</div>
						<button on:click={() => nav('icpo-review', { id: icpo.id })}
							class="px-3 py-1.5 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 rounded-lg text-sm transition">
							Review
						</button>
					</div>
				{/each}
			</div>
		{:else}
			<p class="text-sm text-gray-500 dark:text-gray-400 text-center py-8">No ICPOs generated yet. Click the button above to generate them from submitted discipline sections.</p>
		{/if}
	{/if}
</div>
