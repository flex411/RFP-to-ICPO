<script lang="ts">
	import { onMount } from 'svelte';
	import { icpoGetOffices, icpoCreateOffice, icpoUpdateOffice, icpoDeleteOffice } from '$lib/apis/icpo';

	let offices: any[] = [];
	let loading = true;
	let showForm = false;

	let formData = { name: '', contact_email: '', accounting_contact_email: '', marketing_contact_email: '' };
	let editingId: number | null = null;

	async function load() {
		loading = true;
		try { offices = await icpoGetOffices(); } catch (e) { console.error(e); }
		loading = false;
	}

	onMount(load);

	function resetForm() {
		formData = { name: '', contact_email: '', accounting_contact_email: '', marketing_contact_email: '' };
		editingId = null;
		showForm = false;
	}

	function startEdit(office: any) {
		formData = {
			name: office.name,
			contact_email: office.contact_email || '',
			accounting_contact_email: office.accounting_contact_email || '',
			marketing_contact_email: office.marketing_contact_email || '',
		};
		editingId = office.id;
		showForm = true;
	}

	async function handleSubmit() {
		if (!formData.name.trim()) return;
		try {
			if (editingId) {
				await icpoUpdateOffice(editingId, formData);
			} else {
				await icpoCreateOffice(formData);
			}
			resetForm();
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}

	async function handleDelete(id: number) {
		if (!confirm('Delete this office?')) return;
		try {
			await icpoDeleteOffice(id);
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}
</script>

<div class="p-8 max-w-4xl mx-auto">
	<div class="flex items-center justify-between mb-6">
		<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100">Offices</h1>
		<button on:click={() => { resetForm(); showForm = !showForm; }}
			class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
			{showForm ? 'Cancel' : '+ Add Office'}
		</button>
	</div>

	{#if showForm}
		<form on:submit|preventDefault={handleSubmit}
			class="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-200 dark:border-gray-700 mb-6 space-y-3">
			<div>
				<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name *</label>
				<input type="text" bind:value={formData.name} required
					class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
			</div>
			<div class="grid grid-cols-3 gap-3">
				<div>
					<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Contact Email</label>
					<input type="email" bind:value={formData.contact_email}
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
				</div>
				<div>
					<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Accounting Email</label>
					<input type="email" bind:value={formData.accounting_contact_email}
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
				</div>
				<div>
					<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Marketing Email</label>
					<input type="email" bind:value={formData.marketing_contact_email}
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
				</div>
			</div>
			<button type="submit" class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
				{editingId ? 'Update' : 'Create'} Office
			</button>
		</form>
	{/if}

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else}
		<div class="space-y-2">
			{#each offices as office}
				<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700 flex items-center justify-between">
					<div>
						<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{office.name}</p>
						<p class="text-xs text-gray-500 dark:text-gray-400">{office.contact_email || 'No email'}</p>
					</div>
					<div class="flex gap-2">
						<button on:click={() => startEdit(office)} class="text-xs text-blue-600 dark:text-blue-400 hover:underline">Edit</button>
						<button on:click={() => handleDelete(office.id)} class="text-xs text-red-500 hover:underline">Delete</button>
					</div>
				</div>
			{/each}
		</div>
	{/if}
</div>
