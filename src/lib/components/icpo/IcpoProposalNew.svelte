<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import { icpoCreateProposal, icpoGetOffices, icpoGetUsers, icpoGetClients } from '$lib/apis/icpo';

	const dispatch = createEventDispatcher();

	let title = '';
	let clientName = '';
	let projectName = '';
	let projectDescription = '';
	let leadOfficeId: number | null = null;
	let leadContactId: number | null = null;

	let offices: any[] = [];
	let users: any[] = [];
	let clients: any[] = [];
	let saving = false;
	let error = '';

	onMount(async () => {
		try {
			[offices, users, clients] = await Promise.all([
				icpoGetOffices(),
				icpoGetUsers(),
				icpoGetClients(),
			]);
		} catch (e) {
			console.error('Failed to load form data:', e);
		}
	});

	async function handleSubmit() {
		if (!title.trim()) {
			error = 'Title is required';
			return;
		}
		saving = true;
		error = '';
		try {
			const proposal = await icpoCreateProposal({
				title: title.trim(),
				client_name: clientName.trim() || null,
				project_name: projectName.trim() || null,
				project_description: projectDescription.trim() || null,
				lead_office_id: leadOfficeId,
				lead_contact_id: leadContactId,
			});
			dispatch('navigate', { view: 'proposal-detail', params: { id: proposal.id } });
		} catch (e: any) {
			error = e.message || 'Failed to create proposal';
		}
		saving = false;
	}

	function nav(view: string, params: Record<string, any> = {}) {
		dispatch('navigate', { view, params });
	}
</script>

<div class="p-8 max-w-3xl mx-auto">
	<button on:click={() => nav('proposals')}
		class="text-sm text-blue-600 dark:text-blue-400 hover:underline mb-4 inline-block">
		← Back to Proposals
	</button>

	<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100 mb-6">New Proposal</h1>

	{#if error}
		<div class="mb-4 p-3 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-sm text-red-700 dark:text-red-300">
			{error}
		</div>
	{/if}

	<form on:submit|preventDefault={handleSubmit} class="space-y-5 bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-200 dark:border-gray-700">
		<div>
			<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Title *</label>
			<input type="text" bind:value={title} required
				class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-blue-500" />
		</div>

		<div>
			<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Client Name</label>
			<input type="text" bind:value={clientName} list="client-list"
				class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-blue-500" />
			<datalist id="client-list">
				{#each clients as c}
					<option value={c.name} />
				{/each}
			</datalist>
		</div>

		<div>
			<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Project Name</label>
			<input type="text" bind:value={projectName}
				class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-blue-500" />
		</div>

		<div>
			<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Project Description</label>
			<textarea bind:value={projectDescription} rows="3"
				class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-blue-500"></textarea>
		</div>

		<div class="grid grid-cols-2 gap-4">
			<div>
				<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Lead Office</label>
				<select bind:value={leadOfficeId}
					class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100">
					<option value={null}>Select...</option>
					{#each offices as office}
						<option value={office.id}>{office.name}</option>
					{/each}
				</select>
			</div>
			<div>
				<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Lead Contact</label>
				<select bind:value={leadContactId}
					class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100">
					<option value={null}>Select...</option>
					{#each users as u}
						<option value={u.id}>{u.name}</option>
					{/each}
				</select>
			</div>
		</div>

		<div class="flex gap-3 pt-2">
			<button type="submit" disabled={saving}
				class="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white rounded-lg text-sm font-medium transition">
				{saving ? 'Creating...' : 'Create Proposal'}
			</button>
			<button type="button" on:click={() => nav('proposals')}
				class="px-5 py-2.5 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 rounded-lg text-sm font-medium transition">
				Cancel
			</button>
		</div>
	</form>
</div>
