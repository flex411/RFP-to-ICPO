<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import {
		icpoGetDiscipline, icpoAcceptDiscipline, icpoDeclineDiscipline,
		icpoSubmitDiscipline, icpoSaveDisciplineScope, icpoSaveDisciplineFee,
		icpoSaveDisciplineExclusions,
	} from '$lib/apis/icpo';

	export let sectionId: number;
	const dispatch = createEventDispatcher();

	let section: any = null;
	let loading = true;
	let activeTab = 'scope';

	// Fee editing
	let feeFormat = 'lump_sum';
	let feeData: any = {};

	// Exclusions
	let exclusions: string[] = [];
	let newExclusion = '';

	async function loadSection() {
		loading = true;
		try {
			section = await icpoGetDiscipline(sectionId);
			feeFormat = section.fee_format || 'lump_sum';
			feeData = { ...section.fee_data };
			exclusions = [...(section.exclusions || [])];
		} catch (e) {
			console.error('Failed to load section:', e);
		}
		loading = false;
	}

	onMount(loadSection);

	function nav(view: string, params: Record<string, any> = {}) {
		dispatch('navigate', { view, params });
	}

	async function handleAccept() {
		await icpoAcceptDiscipline(sectionId);
		await loadSection();
	}

	async function handleDecline() {
		if (!confirm('Decline this discipline section?')) return;
		await icpoDeclineDiscipline(sectionId);
		await loadSection();
	}

	async function handleSubmit() {
		if (!confirm('Submit this section? This marks it as complete.')) return;
		await icpoSubmitDiscipline(sectionId);
		await loadSection();
	}

	async function handleSaveScope() {
		const items = section.scope_items.map((item: any, idx: number) => ({
			scope_paragraph_id: item.scope_paragraph_id,
			order_index: idx,
			is_included: item.is_included,
			override_text: item.override_text || null,
		}));
		await icpoSaveDisciplineScope(sectionId, items);
		await loadSection();
	}

	async function handleSaveFee() {
		await icpoSaveDisciplineFee(sectionId, feeFormat, feeData);
		await loadSection();
	}

	async function handleSaveExclusions() {
		await icpoSaveDisciplineExclusions(sectionId, exclusions);
		await loadSection();
	}

	function addExclusion() {
		if (newExclusion.trim()) {
			exclusions = [...exclusions, newExclusion.trim()];
			newExclusion = '';
		}
	}

	function removeExclusion(idx: number) {
		exclusions = exclusions.filter((_, i) => i !== idx);
	}

	function toggleIncluded(idx: number) {
		section.scope_items[idx].is_included = !section.scope_items[idx].is_included;
		section = section; // trigger reactivity
	}
</script>

<div class="p-8 max-w-5xl mx-auto">
	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else if section}
		<button on:click={() => nav('proposal-detail', { id: section.proposal_id })}
			class="text-sm text-blue-600 dark:text-blue-400 hover:underline mb-4 inline-block">
			← Back to Proposal
		</button>

		<div class="flex items-center justify-between mb-6">
			<div>
				<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100">{section.discipline}</h1>
				<p class="text-sm text-gray-500 dark:text-gray-400">{section.office?.name || 'No office'} · Status: {section.status}</p>
			</div>
			<div class="flex gap-2">
				{#if section.status === 'invited'}
					<button on:click={handleAccept} class="px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm transition">Accept</button>
					<button on:click={handleDecline} class="px-3 py-1.5 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm transition">Decline</button>
				{/if}
				{#if section.status === 'accepted'}
					<button on:click={handleSubmit} class="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm transition">Submit</button>
				{/if}
			</div>
		</div>

		<!-- Tabs -->
		<div class="flex space-x-1 border-b border-gray-200 dark:border-gray-700 mb-6">
			{#each ['scope', 'fee', 'exclusions'] as tab}
				<button on:click={() => activeTab = tab}
					class="px-4 py-2 text-sm font-medium transition border-b-2 {activeTab === tab
						? 'border-blue-500 text-blue-600 dark:text-blue-400'
						: 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700'}">
					{tab.charAt(0).toUpperCase() + tab.slice(1)}
				</button>
			{/each}
		</div>

		{#if activeTab === 'scope'}
			<div class="space-y-3">
				{#if section.scope_items?.length > 0}
					{#each section.scope_items as item, idx}
						<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700">
							<div class="flex items-start gap-3">
								<input type="checkbox" checked={item.is_included}
									on:change={() => toggleIncluded(idx)}
									class="mt-1 rounded border-gray-300 dark:border-gray-600" />
								<div class="flex-1">
									<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{item.paragraph?.title || 'Untitled'}</p>
									<p class="text-sm text-gray-600 dark:text-gray-300 mt-1 whitespace-pre-wrap">{item.override_text || item.paragraph?.body_text || ''}</p>
									<textarea bind:value={item.override_text} rows="2" placeholder="Override text (optional)"
										class="mt-2 w-full px-3 py-2 text-sm border border-gray-200 dark:border-gray-600 rounded-lg bg-gray-50 dark:bg-gray-700 text-gray-800 dark:text-gray-100"></textarea>
								</div>
							</div>
						</div>
					{/each}
					<button on:click={handleSaveScope}
						class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
						Save Scope
					</button>
				{:else}
					<p class="text-sm text-gray-500 dark:text-gray-400 text-center py-8">No scope paragraphs linked. Add from the scope library.</p>
				{/if}
			</div>

		{:else if activeTab === 'fee'}
			<div class="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-200 dark:border-gray-700 space-y-4">
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Fee Format</label>
					<select bind:value={feeFormat}
						class="w-full max-w-xs px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm">
						<option value="lump_sum">Lump Sum</option>
						<option value="total_only">Total Only</option>
						<option value="phase_breakdown">Phase Breakdown</option>
					</select>
				</div>

				{#if feeFormat === 'lump_sum'}
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Amount ($)</label>
						<input type="number" step="0.01" bind:value={feeData.amount}
							class="w-full max-w-xs px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Narrative</label>
						<textarea bind:value={feeData.narrative} rows="2"
							class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm"></textarea>
					</div>
				{:else if feeFormat === 'total_only'}
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Total ($)</label>
						<input type="number" step="0.01" bind:value={feeData.total}
							class="w-full max-w-xs px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
					</div>
				{:else if feeFormat === 'phase_breakdown'}
					<div class="grid grid-cols-2 gap-4">
						{#each [['sd', 'Schematic Design'], ['dd', 'Design Development'], ['cd', 'Construction Documents'], ['bn', 'Bid & Negotiation'], ['ca', 'Construction Admin']] as [key, label]}
							<div>
								<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">{label} ($)</label>
								<input type="number" step="0.01" bind:value={feeData.phases[key]}
									on:input={() => { if (!feeData.phases) feeData.phases = {}; }}
									class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
							</div>
						{/each}
					</div>
				{/if}

				<button on:click={handleSaveFee}
					class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
					Save Fee
				</button>
			</div>

		{:else if activeTab === 'exclusions'}
			<div class="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-200 dark:border-gray-700 space-y-4">
				<div class="flex gap-2">
					<input type="text" bind:value={newExclusion} placeholder="Add exclusion..."
						on:keydown={(e) => { if (e.key === 'Enter') addExclusion(); }}
						class="flex-1 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
					<button on:click={addExclusion} class="px-3 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 rounded-lg text-sm transition">Add</button>
				</div>
				{#if exclusions.length > 0}
					<ul class="space-y-2">
						{#each exclusions as exc, idx}
							<li class="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-850 rounded-lg">
								<span class="text-sm text-gray-800 dark:text-gray-100">{exc}</span>
								<button on:click={() => removeExclusion(idx)} class="text-red-500 hover:text-red-700 text-sm">✕</button>
							</li>
						{/each}
					</ul>
				{/if}
				<button on:click={handleSaveExclusions}
					class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
					Save Exclusions
				</button>
			</div>
		{/if}
	{/if}
</div>
