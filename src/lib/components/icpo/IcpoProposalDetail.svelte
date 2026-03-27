<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import {
		icpoGetProposal, icpoUpdateProposal, icpoChangeProposalStatus,
		icpoDeleteProposal, icpoInviteDiscipline, icpoGetOffices,
		icpoGetAuditLogs, icpoExportDocxUrl, icpoGetClients, icpoGetUsers,
	} from '$lib/apis/icpo';

	export let proposalId: number;
	const dispatch = createEventDispatcher();

	let proposal: any = null;
	let loading = true;
	let activeTab = 'overview';
	let offices: any[] = [];
	let clients: any[] = [];
	let users: any[] = [];
	let auditLogs: any[] = [];

	// Invite form
	let inviteOfficeId: number | null = null;
	let inviteDiscipline = '';
	const disciplines = ['Mechanical', 'Electrical', 'Plumbing', 'Telecom', 'Security', 'Audiovisual', 'Structural', 'Civil', 'Acoustics', 'Geothermal', 'Commissioning', 'Building Envelope', 'Energy Modeling'];

	// Edit form
	let editing = false;
	let editData: any = {};

	const statusColors: Record<string, string> = {
		draft: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
		sent_to_client: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
		awarded: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
		lost: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
		no_go: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300',
	};

	const sectionStatusColors: Record<string, string> = {
		invited: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
		accepted: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
		submitted: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
		declined: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
	};

	async function loadProposal() {
		loading = true;
		try {
			[proposal, offices, clients, users] = await Promise.all([
				icpoGetProposal(proposalId),
				icpoGetOffices(),
				icpoGetClients(),
				icpoGetUsers(),
			]);
		} catch (e) {
			console.error('Failed to load proposal:', e);
		}
		loading = false;
	}

	async function loadAuditLogs() {
		try {
			auditLogs = await icpoGetAuditLogs(proposalId);
		} catch (e) {
			console.error('Failed to load audit logs:', e);
		}
	}

	onMount(loadProposal);

	function nav(view: string, params: Record<string, any> = {}) {
		dispatch('navigate', { view, params });
	}

	async function handleStatusChange(newStatus: string) {
		if (!confirm(`Change status to "${newStatus.replace(/_/g, ' ')}"?`)) return;
		try {
			await icpoChangeProposalStatus(proposalId, newStatus);
			await loadProposal();
		} catch (e: any) {
			alert(e.message);
		}
	}

	async function handleDelete() {
		if (!confirm('Delete this proposal? This cannot be undone.')) return;
		try {
			await icpoDeleteProposal(proposalId);
			nav('proposals');
		} catch (e: any) {
			alert(e.message);
		}
	}

	async function handleInvite() {
		if (!inviteOfficeId || !inviteDiscipline) return;
		try {
			await icpoInviteDiscipline(proposalId, { office_id: inviteOfficeId, discipline: inviteDiscipline });
			inviteOfficeId = null;
			inviteDiscipline = '';
			await loadProposal();
		} catch (e: any) {
			alert(e.message);
		}
	}

	function startEdit() {
		editData = {
			title: proposal.title,
			client_name: proposal.client_name || '',
			project_name: proposal.project_name || '',
			project_description: proposal.project_description || '',
			lead_office_id: proposal.lead_office_id,
			lead_contact_id: proposal.lead_contact_id,
		};
		editing = true;
	}

	async function saveEdit() {
		try {
			await icpoUpdateProposal(proposalId, editData);
			editing = false;
			await loadProposal();
		} catch (e: any) {
			alert(e.message);
		}
	}

	function handleTabClick(tab: string) {
		activeTab = tab;
		if (tab === 'audit') loadAuditLogs();
	}

	function formatFee(n: number) {
		return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);
	}
</script>

<div class="p-8 max-w-6xl mx-auto">
	<button on:click={() => nav('proposals')}
		class="text-sm text-blue-600 dark:text-blue-400 hover:underline mb-4 inline-block">
		← Back to Proposals
	</button>

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else if proposal}
		<!-- Header -->
		<div class="flex items-start justify-between mb-6">
			<div>
				<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100">{proposal.title}</h1>
				{#if proposal.project_name}
					<p class="text-gray-500 dark:text-gray-400 mt-1">{proposal.project_name}</p>
				{/if}
			</div>
			<span class="inline-flex px-3 py-1 text-sm font-medium rounded-full {statusColors[proposal.status] || ''}">
				{proposal.status.replace(/_/g, ' ')}
			</span>
		</div>

		<!-- Tabs -->
		<div class="flex space-x-1 border-b border-gray-200 dark:border-gray-700 mb-6 overflow-x-auto">
			{#each ['overview', 'disciplines', 'fees', 'exclusions', 'export', 'icpos', 'audit'] as tab}
				<button on:click={() => handleTabClick(tab)}
					class="px-4 py-2 text-sm font-medium whitespace-nowrap transition border-b-2 {activeTab === tab
						? 'border-blue-500 text-blue-600 dark:text-blue-400'
						: 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}">
					{tab.charAt(0).toUpperCase() + tab.slice(1)}
				</button>
			{/each}
		</div>

		<!-- Tab Content -->
		{#if activeTab === 'overview'}
			<div class="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-200 dark:border-gray-700">
				{#if editing}
					<div class="space-y-4">
						<div>
							<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Title</label>
							<input type="text" bind:value={editData.title}
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100" />
						</div>
						<div>
							<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Client</label>
							<input type="text" bind:value={editData.client_name}
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100" />
						</div>
						<div>
							<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Project Name</label>
							<input type="text" bind:value={editData.project_name}
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100" />
						</div>
						<div>
							<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Description</label>
							<textarea bind:value={editData.project_description} rows="3"
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100"></textarea>
						</div>
						<div class="grid grid-cols-2 gap-4">
							<div>
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Lead Office</label>
								<select bind:value={editData.lead_office_id}
									class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100">
									<option value={null}>Select...</option>
									{#each offices as office}
										<option value={office.id}>{office.name}</option>
									{/each}
								</select>
							</div>
							<div>
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Lead Contact</label>
								<select bind:value={editData.lead_contact_id}
									class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100">
									<option value={null}>Select...</option>
									{#each users as u}
										<option value={u.id}>{u.name}</option>
									{/each}
								</select>
							</div>
						</div>
						<div class="flex gap-3">
							<button on:click={saveEdit} class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">Save</button>
							<button on:click={() => editing = false} class="px-4 py-2 bg-gray-200 dark:bg-gray-700 text-gray-800 dark:text-gray-200 rounded-lg text-sm font-medium transition">Cancel</button>
						</div>
					</div>
				{:else}
					<div class="grid grid-cols-2 gap-6">
						<div>
							<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Client</p>
							<p class="text-sm text-gray-800 dark:text-gray-100 mt-1">{proposal.client_name || '—'}</p>
						</div>
						<div>
							<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Lead Office</p>
							<p class="text-sm text-gray-800 dark:text-gray-100 mt-1">{proposal.lead_office?.name || '—'}</p>
						</div>
						<div>
							<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Lead Contact</p>
							<p class="text-sm text-gray-800 dark:text-gray-100 mt-1">{proposal.lead_contact?.name || '—'}</p>
						</div>
						<div>
							<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Created</p>
							<p class="text-sm text-gray-800 dark:text-gray-100 mt-1">{proposal.created_at ? new Date(proposal.created_at).toLocaleDateString() : '—'}</p>
						</div>
						{#if proposal.project_description}
							<div class="col-span-2">
								<p class="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">Description</p>
								<p class="text-sm text-gray-800 dark:text-gray-100 mt-1 whitespace-pre-wrap">{proposal.project_description}</p>
							</div>
						{/if}
					</div>

					<div class="flex flex-wrap gap-2 mt-6 pt-4 border-t border-gray-200 dark:border-gray-700">
						<button on:click={startEdit} class="px-3 py-1.5 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 rounded-lg text-sm transition">Edit</button>
						{#if proposal.status === 'draft'}
							<button on:click={() => handleStatusChange('sent_to_client')} class="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm transition">Send to Client</button>
						{/if}
						{#if proposal.status === 'sent_to_client'}
							<button on:click={() => handleStatusChange('awarded')} class="px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm transition">Mark Awarded</button>
							<button on:click={() => handleStatusChange('lost')} class="px-3 py-1.5 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm transition">Mark Lost</button>
						{/if}
						<button on:click={handleDelete} class="px-3 py-1.5 bg-red-100 dark:bg-red-900/30 hover:bg-red-200 dark:hover:bg-red-900/50 text-red-700 dark:text-red-300 rounded-lg text-sm transition">Delete</button>
					</div>
				{/if}
			</div>

		{:else if activeTab === 'disciplines'}
			<div class="space-y-4">
				<!-- Invite Form -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700">
					<h3 class="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">Invite Discipline</h3>
					<div class="flex gap-3 items-end">
						<div class="flex-1">
							<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Office</label>
							<select bind:value={inviteOfficeId}
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm">
								<option value={null}>Select office...</option>
								{#each offices as office}
									<option value={office.id}>{office.name}</option>
								{/each}
							</select>
						</div>
						<div class="flex-1">
							<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">Discipline</label>
							<select bind:value={inviteDiscipline}
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 text-sm">
								<option value="">Select discipline...</option>
								{#each disciplines as d}
									<option value={d}>{d}</option>
								{/each}
							</select>
						</div>
						<button on:click={handleInvite} disabled={!inviteOfficeId || !inviteDiscipline}
							class="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-lg text-sm font-medium transition">
							Invite
						</button>
					</div>
				</div>

				<!-- Sections List -->
				{#if proposal.discipline_sections?.length > 0}
					{#each proposal.discipline_sections as section}
						<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700">
							<div class="flex items-center justify-between">
								<div>
									<h3 class="text-sm font-semibold text-gray-800 dark:text-gray-100">{section.discipline}</h3>
									<p class="text-xs text-gray-500 dark:text-gray-400">{section.office?.name || 'No office'}</p>
								</div>
								<div class="flex items-center gap-3">
									<span class="inline-flex px-2 py-1 text-xs font-medium rounded-full {sectionStatusColors[section.status] || ''}">
										{section.status}
									</span>
									{#if section.total_fee > 0}
										<span class="text-sm font-medium text-gray-700 dark:text-gray-300">{formatFee(section.total_fee)}</span>
									{/if}
									<button on:click={() => nav('discipline-edit', { id: section.id })}
										class="px-3 py-1 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 rounded-lg text-xs transition">
										Edit
									</button>
								</div>
							</div>
						</div>
					{/each}
				{:else}
					<p class="text-sm text-gray-500 dark:text-gray-400 text-center py-8">No discipline sections yet. Use the form above to invite one.</p>
				{/if}
			</div>

		{:else if activeTab === 'fees'}
			<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
				<table class="w-full">
					<thead class="bg-gray-50 dark:bg-gray-850">
						<tr>
							<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Discipline</th>
							<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Office</th>
							<th class="text-left px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Format</th>
							<th class="text-right px-4 py-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase">Fee</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-gray-100 dark:divide-gray-700">
						{#each (proposal.discipline_sections || []).filter((s) => s.status === 'submitted' && s.total_fee > 0) as section}
							<tr>
								<td class="px-4 py-3 text-sm text-gray-800 dark:text-gray-100">{section.discipline}</td>
								<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-300">{section.office?.name || '—'}</td>
								<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-300">{(section.fee_format || '').replace(/_/g, ' ')}</td>
								<td class="px-4 py-3 text-sm text-right font-medium text-gray-800 dark:text-gray-100">{formatFee(section.total_fee)}</td>
							</tr>
						{/each}
					</tbody>
					<tfoot class="bg-gray-50 dark:bg-gray-850">
						<tr>
							<td colspan="3" class="px-4 py-3 text-sm font-semibold text-gray-800 dark:text-gray-100">Total</td>
							<td class="px-4 py-3 text-sm text-right font-bold text-gray-800 dark:text-gray-100">
								{formatFee((proposal.discipline_sections || []).filter((s) => s.status === 'submitted').reduce((sum, s) => sum + (s.total_fee || 0), 0))}
							</td>
						</tr>
					</tfoot>
				</table>
			</div>

		{:else if activeTab === 'exclusions'}
			<div class="space-y-4">
				{#each (proposal.discipline_sections || []).filter((s) => s.exclusions?.length > 0) as section}
					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700">
						<h3 class="text-sm font-semibold text-gray-800 dark:text-gray-100 mb-2">{section.discipline}</h3>
						<ul class="list-disc list-inside space-y-1">
							{#each section.exclusions as exc}
								<li class="text-sm text-gray-600 dark:text-gray-300">{exc}</li>
							{/each}
						</ul>
					</div>
				{:else}
					<p class="text-sm text-gray-500 dark:text-gray-400 text-center py-8">No exclusions defined yet.</p>
				{/each}
			</div>

		{:else if activeTab === 'export'}
			<div class="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-200 dark:border-gray-700">
				<h3 class="text-lg font-semibold text-gray-800 dark:text-gray-100 mb-4">Export Proposal</h3>
				<a href={icpoExportDocxUrl(proposalId)} target="_blank"
					class="inline-flex items-center px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
					📄 Download DOCX
				</a>
			</div>

		{:else if activeTab === 'icpos'}
			<div class="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-200 dark:border-gray-700">
				{#if proposal.status === 'awarded'}
					<div class="flex items-center justify-between mb-4">
						<h3 class="text-lg font-semibold text-gray-800 dark:text-gray-100">ICPOs</h3>
						<button on:click={() => nav('icpo-list', { proposalId: proposal.id })}
							class="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition">
							Manage ICPOs
						</button>
					</div>
				{/if}
				{#if proposal.icpos?.length > 0}
					<div class="space-y-2">
						{#each proposal.icpos as icpo}
							<div class="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-850 rounded-lg">
								<div>
									<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{icpo.sub_office?.name || 'Unknown'}</p>
									<p class="text-xs text-gray-500 dark:text-gray-400">{formatFee(icpo.fee_amount)}</p>
								</div>
								<div class="flex items-center gap-3">
									<span class="text-xs px-2 py-1 rounded-full {icpo.status === 'signed' ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300' : icpo.status === 'rejected' ? 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300' : 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300'}">
										{icpo.status}
									</span>
									<button on:click={() => nav('icpo-review', { id: icpo.id })}
										class="text-xs text-blue-600 dark:text-blue-400 hover:underline">Review</button>
								</div>
							</div>
						{/each}
					</div>
				{:else}
					<p class="text-sm text-gray-500 dark:text-gray-400">No ICPOs generated yet.</p>
				{/if}
			</div>

		{:else if activeTab === 'audit'}
			<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
				{#if auditLogs.length > 0}
					<div class="divide-y divide-gray-100 dark:divide-gray-700">
						{#each auditLogs as log}
							<div class="px-4 py-3">
								<div class="flex items-center justify-between">
									<p class="text-sm font-medium text-gray-800 dark:text-gray-100">{log.action.replace(/_/g, ' ')}</p>
									<p class="text-xs text-gray-500 dark:text-gray-400">{log.created_at ? new Date(log.created_at).toLocaleString() : ''}</p>
								</div>
								{#if log.user}
									<p class="text-xs text-gray-500 dark:text-gray-400">by {log.user.name}</p>
								{/if}
							</div>
						{/each}
					</div>
				{:else}
					<p class="text-sm text-gray-500 dark:text-gray-400 p-4">No audit logs yet.</p>
				{/if}
			</div>
		{/if}
	{/if}
</div>
