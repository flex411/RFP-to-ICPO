<script lang="ts">
	import { onMount } from 'svelte';
	import { icpoGetMe, icpoLogin } from '$lib/apis/icpo';
	import IcpoDashboard from './IcpoDashboard.svelte';
	import IcpoProposalList from './IcpoProposalList.svelte';
	import IcpoProposalDetail from './IcpoProposalDetail.svelte';
	import IcpoProposalNew from './IcpoProposalNew.svelte';
	import IcpoDisciplineEdit from './IcpoDisciplineEdit.svelte';
	import IcpoIcpoList from './IcpoIcpoList.svelte';
	import IcpoIcpoReview from './IcpoIcpoReview.svelte';
	import IcpoNotifications from './IcpoNotifications.svelte';
	import IcpoAdminOffices from './IcpoAdminOffices.svelte';
	import IcpoAdminClients from './IcpoAdminClients.svelte';
	import IcpoAdminScopeLibrary from './IcpoAdminScopeLibrary.svelte';
	import IcpoLogin from './IcpoLogin.svelte';

	let icpoUser: any = null;
	let loading = true;
	let currentView = 'dashboard';
	let viewParams: Record<string, any> = {};

	function navigate(view: string, params: Record<string, any> = {}) {
		currentView = view;
		viewParams = params;
	}

	async function checkAuth() {
		try {
			icpoUser = await icpoGetMe();
			loading = false;
		} catch {
			icpoUser = null;
			loading = false;
		}
	}

	function handleLogin(event: CustomEvent) {
		icpoUser = event.detail;
		currentView = 'dashboard';
	}

	function handleLogout() {
		icpoUser = null;
		currentView = 'dashboard';
	}

	onMount(() => {
		checkAuth();
	});
</script>

<div class="flex h-full bg-white dark:bg-gray-900">
	{#if loading}
		<div class="flex items-center justify-center w-full">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else if !icpoUser}
		<IcpoLogin on:login={handleLogin} />
	{:else}
		<!-- ICPO Sidebar -->
		<div class="w-56 bg-gray-50 dark:bg-gray-850 border-r border-gray-200 dark:border-gray-700 flex flex-col shrink-0">
			<div class="p-4 border-b border-gray-200 dark:border-gray-700">
				<h2 class="text-lg font-bold text-gray-800 dark:text-gray-100">RFP-to-ICPO</h2>
				<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">{icpoUser.name} ({icpoUser.role})</p>
			</div>
			<nav class="flex-1 overflow-y-auto p-2 space-y-1">
				<button class="w-full text-left px-3 py-2 rounded-lg text-sm transition {currentView === 'dashboard' ? 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 font-medium' : 'text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'}"
					on:click={() => navigate('dashboard')}>
					📊 Dashboard
				</button>
				<button class="w-full text-left px-3 py-2 rounded-lg text-sm transition {currentView.startsWith('proposal') ? 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 font-medium' : 'text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'}"
					on:click={() => navigate('proposals')}>
					📋 Proposals
				</button>
				<button class="w-full text-left px-3 py-2 rounded-lg text-sm transition {currentView === 'notifications' ? 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 font-medium' : 'text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'}"
					on:click={() => navigate('notifications')}>
					🔔 Notifications
				</button>
				{#if icpoUser.role === 'admin'}
					<div class="pt-2 mt-2 border-t border-gray-200 dark:border-gray-700">
						<p class="px-3 text-xs font-semibold text-gray-400 dark:text-gray-500 uppercase mb-1">Admin</p>
						<button class="w-full text-left px-3 py-2 rounded-lg text-sm transition {currentView === 'admin-offices' ? 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 font-medium' : 'text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'}"
							on:click={() => navigate('admin-offices')}>
							🏢 Offices
						</button>
						<button class="w-full text-left px-3 py-2 rounded-lg text-sm transition {currentView === 'admin-clients' ? 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 font-medium' : 'text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'}"
							on:click={() => navigate('admin-clients')}>
							👥 Clients
						</button>
						<button class="w-full text-left px-3 py-2 rounded-lg text-sm transition {currentView === 'admin-scope' ? 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 font-medium' : 'text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'}"
							on:click={() => navigate('admin-scope')}>
							📝 Scope Library
						</button>
					</div>
				{/if}
			</nav>
			<div class="p-2 border-t border-gray-200 dark:border-gray-700">
				<button class="w-full text-left px-3 py-2 rounded-lg text-sm text-gray-500 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700 transition"
					on:click={handleLogout}>
					🚪 Sign Out
				</button>
			</div>
		</div>

		<!-- Main Content -->
		<div class="flex-1 overflow-y-auto">
			{#if currentView === 'dashboard'}
				<IcpoDashboard on:navigate={(e) => navigate(e.detail.view, e.detail.params)} />
			{:else if currentView === 'proposals'}
				<IcpoProposalList on:navigate={(e) => navigate(e.detail.view, e.detail.params)} />
			{:else if currentView === 'proposal-new'}
				<IcpoProposalNew on:navigate={(e) => navigate(e.detail.view, e.detail.params)} />
			{:else if currentView === 'proposal-detail'}
				<IcpoProposalDetail proposalId={viewParams.id} on:navigate={(e) => navigate(e.detail.view, e.detail.params)} />
			{:else if currentView === 'discipline-edit'}
				<IcpoDisciplineEdit sectionId={viewParams.id} on:navigate={(e) => navigate(e.detail.view, e.detail.params)} />
			{:else if currentView === 'icpo-list'}
				<IcpoIcpoList proposalId={viewParams.proposalId} on:navigate={(e) => navigate(e.detail.view, e.detail.params)} />
			{:else if currentView === 'icpo-review'}
				<IcpoIcpoReview icpoId={viewParams.id} on:navigate={(e) => navigate(e.detail.view, e.detail.params)} />
			{:else if currentView === 'notifications'}
				<IcpoNotifications />
			{:else if currentView === 'admin-offices'}
				<IcpoAdminOffices />
			{:else if currentView === 'admin-clients'}
				<IcpoAdminClients />
			{:else if currentView === 'admin-scope'}
				<IcpoAdminScopeLibrary />
			{/if}
		</div>
	{/if}
</div>
