<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import { icpoGetIcpo, icpoSignIcpo, icpoRejectIcpo } from '$lib/apis/icpo';

	export let icpoId: number;
	const dispatch = createEventDispatcher();

	let icpo: any = null;
	let loading = true;

	let signedBy = '';
	let signerTitle = '';
	let signerNotes = '';

	async function load() {
		loading = true;
		try {
			icpo = await icpoGetIcpo(icpoId);
		} catch (e) {
			console.error('Failed to load ICPO:', e);
		}
		loading = false;
	}

	onMount(load);

	function nav(view: string, params: Record<string, any> = {}) {
		dispatch('navigate', { view, params });
	}

	async function handleSign() {
		if (!signedBy.trim() || !signerTitle.trim()) {
			alert('Please enter your name and title.');
			return;
		}
		if (!confirm('Sign this ICPO? This action cannot be undone.')) return;
		try {
			await icpoSignIcpo(icpoId, signedBy, signerTitle);
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}

	async function handleReject() {
		if (!confirm('Reject this ICPO?')) return;
		try {
			await icpoRejectIcpo(icpoId, signerNotes);
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}

	function formatFee(n: number) {
		return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);
	}
</script>

<div class="p-8 max-w-4xl mx-auto">
	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else if icpo}
		<button on:click={() => nav('icpo-list', { proposalId: icpo.proposal_id })}
			class="text-sm text-blue-600 dark:text-blue-400 hover:underline mb-4 inline-block">
			← Back to ICPOs
		</button>

		<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
			<!-- Header -->
			<div class="p-6 border-b border-gray-200 dark:border-gray-700">
				<h1 class="text-xl font-bold text-gray-800 dark:text-gray-100">Intercompany Purchase Order</h1>
				<p class="text-sm text-gray-500 dark:text-gray-400 mt-1">
					{icpo.proposal?.project_name || icpo.proposal?.title || 'Unknown Project'}
				</p>
			</div>

			<!-- Details -->
			<div class="p-6 space-y-4">
				<div class="grid grid-cols-2 gap-4">
					<div>
						<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Charge To (Lead)</p>
						<p class="text-sm text-gray-800 dark:text-gray-100 mt-1">{icpo.proposal?.lead_office?.name || '—'}</p>
					</div>
					<div>
						<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Charge From (Sub)</p>
						<p class="text-sm text-gray-800 dark:text-gray-100 mt-1">{icpo.sub_office?.name || '—'}</p>
					</div>
					<div>
						<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Fee Amount</p>
						<p class="text-lg font-bold text-gray-800 dark:text-gray-100 mt-1">{formatFee(icpo.fee_amount)}</p>
					</div>
					<div>
						<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Status</p>
						<p class="text-sm font-medium mt-1 {icpo.status === 'signed' ? 'text-green-600 dark:text-green-400' : icpo.status === 'rejected' ? 'text-red-600 dark:text-red-400' : 'text-yellow-600 dark:text-yellow-400'}">
							{icpo.status.charAt(0).toUpperCase() + icpo.status.slice(1)}
						</p>
					</div>
				</div>

				{#if icpo.scope_summary}
					<div>
						<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold mb-1">Scope of Work</p>
						<div class="p-3 bg-gray-50 dark:bg-gray-850 rounded-lg text-sm text-gray-800 dark:text-gray-100 whitespace-pre-wrap">
							{icpo.scope_summary}
						</div>
					</div>
				{/if}

				{#if icpo.terms}
					<div>
						<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold mb-1">Terms</p>
						<p class="text-sm text-gray-600 dark:text-gray-300">{icpo.terms}</p>
					</div>
				{/if}

				{#if icpo.signed_by}
					<div class="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
						<p class="text-sm font-medium text-green-700 dark:text-green-300">✓ Signed by {icpo.signed_by}</p>
						<p class="text-xs text-green-600 dark:text-green-400">{icpo.signer_title} · {icpo.signed_at ? new Date(icpo.signed_at).toLocaleString() : ''}</p>
					</div>
				{/if}

				{#if icpo.signer_notes}
					<div class="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
						<p class="text-sm font-medium text-red-700 dark:text-red-300">Rejection Notes:</p>
						<p class="text-sm text-red-600 dark:text-red-400 mt-1">{icpo.signer_notes}</p>
					</div>
				{/if}
			</div>

			<!-- Sign/Reject Actions -->
			{#if icpo.status === 'pending'}
				<div class="p-6 border-t border-gray-200 dark:border-gray-700 space-y-4">
					<h3 class="text-sm font-semibold text-gray-700 dark:text-gray-300">Sign or Reject</h3>
					<div class="grid grid-cols-2 gap-4">
						<div>
							<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Your Name</label>
							<input type="text" bind:value={signedBy}
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
						</div>
						<div>
							<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Your Title</label>
							<input type="text" bind:value={signerTitle}
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
						</div>
					</div>
					<div>
						<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Notes (for rejection)</label>
						<textarea bind:value={signerNotes} rows="2"
							class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm"></textarea>
					</div>
					<div class="flex gap-3">
						<button on:click={handleSign}
							class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm font-medium transition">
							✓ Sign ICPO
						</button>
						<button on:click={handleReject}
							class="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm font-medium transition">
							✕ Reject
						</button>
					</div>
				</div>
			{/if}
		</div>
	{/if}
</div>
