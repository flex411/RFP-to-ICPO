<script lang="ts">
	import { onMount } from 'svelte';
	import { icpoGetScopeLibrary, icpoCreateScope, icpoUpdateScope, icpoDeleteScope } from '$lib/apis/icpo';

	const disciplines = ['Mechanical', 'Electrical', 'Plumbing', 'Telecom', 'Security', 'Audiovisual', 'Structural', 'Civil', 'Acoustics', 'Geothermal', 'Commissioning', 'Building Envelope', 'Energy Modeling'];

	let paragraphs: any[] = [];
	let loading = true;
	let filterDiscipline = '';
	let showForm = false;

	let formData = { discipline: '', title: '', body_text: '', is_default: false, tags: [] as string[] };
	let editingId: number | null = null;
	let tagsInput = '';

	async function load() {
		loading = true;
		try { paragraphs = await icpoGetScopeLibrary(filterDiscipline || undefined); } catch (e) { console.error(e); }
		loading = false;
	}

	onMount(load);

	function resetForm() {
		formData = { discipline: '', title: '', body_text: '', is_default: false, tags: [] };
		editingId = null;
		tagsInput = '';
		showForm = false;
	}

	function startEdit(p: any) {
		formData = { discipline: p.discipline, title: p.title, body_text: p.body_text, is_default: p.is_default, tags: p.tags || [] };
		tagsInput = (p.tags || []).join(', ');
		editingId = p.id;
		showForm = true;
	}

	async function handleSubmit() {
		if (!formData.discipline || !formData.title || !formData.body_text) {
			alert('Discipline, title, and body text are required.');
			return;
		}
		formData.tags = tagsInput.split(',').map((t) => t.trim()).filter(Boolean);
		try {
			if (editingId) {
				await icpoUpdateScope(editingId, formData);
			} else {
				await icpoCreateScope(formData);
			}
			resetForm();
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}

	async function handleDelete(id: number) {
		if (!confirm('Delete this scope paragraph?')) return;
		try {
			await icpoDeleteScope(id);
			await load();
		} catch (e: any) {
			alert(e.message);
		}
	}

	// Group paragraphs by discipline
	$: grouped = paragraphs.reduce((acc, p) => {
		const key = p.discipline;
		if (!acc[key]) acc[key] = [];
		acc[key].push(p);
		return acc;
	}, {} as Record<string, any[]>);
</script>

<div class="p-8 max-w-5xl mx-auto">
	<div class="flex items-center justify-between mb-6">
		<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100">Scope Library</h1>
		<button on:click={() => { resetForm(); showForm = !showForm; }}
			class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
			{showForm ? 'Cancel' : '+ Add Paragraph'}
		</button>
	</div>

	<div class="mb-4">
		<select bind:value={filterDiscipline} on:change={load}
			class="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm">
			<option value="">All Disciplines</option>
			{#each disciplines as d}
				<option value={d}>{d}</option>
			{/each}
		</select>
	</div>

	{#if showForm}
		<form on:submit|preventDefault={handleSubmit}
			class="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-200 dark:border-gray-700 mb-6 space-y-3">
			<div class="grid grid-cols-2 gap-3">
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Discipline *</label>
					<select bind:value={formData.discipline} required
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm">
						<option value="">Select...</option>
						{#each disciplines as d}
							<option value={d}>{d}</option>
						{/each}
					</select>
				</div>
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Title/Phase *</label>
					<input type="text" bind:value={formData.title} required
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
				</div>
			</div>
			<div>
				<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Body Text *</label>
				<textarea bind:value={formData.body_text} rows="4" required
					class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm"></textarea>
			</div>
			<div class="grid grid-cols-2 gap-3">
				<div>
					<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Tags (comma-separated)</label>
					<input type="text" bind:value={tagsInput}
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm" />
				</div>
				<div class="flex items-end">
					<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300">
						<input type="checkbox" bind:checked={formData.is_default} class="rounded border-gray-300 dark:border-gray-600" />
						Default for discipline
					</label>
				</div>
			</div>
			<button type="submit" class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
				{editingId ? 'Update' : 'Create'} Paragraph
			</button>
		</form>
	{/if}

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else}
		{#each Object.entries(grouped) as [discipline, items]}
			<div class="mb-6">
				<h2 class="text-lg font-semibold text-gray-800 dark:text-gray-100 mb-3">{discipline}</h2>
				<div class="space-y-2">
					{#each items as p}
						<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700">
							<div class="flex items-start justify-between">
								<div class="flex-1">
									<div class="flex items-center gap-2">
										<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{p.title}</p>
										{#if p.is_default}
											<span class="text-xs px-1.5 py-0.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded">Default</span>
										{/if}
									</div>
									<p class="text-sm text-gray-600 dark:text-gray-300 mt-1 line-clamp-2">{p.body_text}</p>
								</div>
								<div class="flex gap-2 ml-4 shrink-0">
									<button on:click={() => startEdit(p)} class="text-xs text-blue-600 dark:text-blue-400 hover:underline">Edit</button>
									<button on:click={() => handleDelete(p.id)} class="text-xs text-red-500 hover:underline">Delete</button>
								</div>
							</div>
						</div>
					{/each}
				</div>
			</div>
		{/each}
	{/if}
</div>
