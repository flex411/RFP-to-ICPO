<script lang="ts">
	import { onMount } from 'svelte';
	import { icpoGetNotifications, icpoMarkNotificationRead } from '$lib/apis/icpo';

	let notifications: any[] = [];
	let loading = true;

	async function load() {
		loading = true;
		try {
			notifications = await icpoGetNotifications();
		} catch (e) {
			console.error('Failed to load notifications:', e);
		}
		loading = false;
	}

	onMount(load);

	async function markRead(id: number) {
		await icpoMarkNotificationRead(id);
		await load();
	}

	const typeLabels: Record<string, string> = {
		invite_sent: '📨 Invite Sent',
		section_submitted: '✅ Section Submitted',
		proposal_sent_to_client: '📤 Sent to Client',
		awarded: '🏆 Awarded',
		icpo_issued: '📄 ICPO Issued',
		icpo_signed: '✍️ ICPO Signed',
	};
</script>

<div class="p-8 max-w-4xl mx-auto">
	<h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100 mb-6">Notifications</h1>

	{#if loading}
		<div class="flex justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
		</div>
	{:else if notifications.length === 0}
		<p class="text-sm text-gray-500 dark:text-gray-400 text-center py-8">No notifications.</p>
	{:else}
		<div class="space-y-2">
			{#each notifications as n}
				<div class="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700 flex items-start justify-between {n.delivery_status === 'pending' ? 'border-l-4 border-l-blue-500' : ''}">
					<div>
						<p class="text-sm font-medium text-gray-800 dark:text-gray-100">
							{typeLabels[n.type] || n.type}
						</p>
						{#if n.payload?.project_name}
							<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">Project: {n.payload.project_name}</p>
						{/if}
						{#if n.payload?.discipline}
							<p class="text-xs text-gray-500 dark:text-gray-400">Discipline: {n.payload.discipline}</p>
						{/if}
						{#if n.payload?.fee_amount}
							<p class="text-xs text-gray-500 dark:text-gray-400">Fee: ${n.payload.fee_amount.toLocaleString()}</p>
						{/if}
						<p class="text-xs text-gray-400 dark:text-gray-500 mt-1">{n.sent_at || 'Pending'}</p>
					</div>
					{#if n.delivery_status === 'pending'}
						<button on:click={() => markRead(n.id)}
							class="text-xs text-blue-600 dark:text-blue-400 hover:underline shrink-0">
							Mark read
						</button>
					{/if}
				</div>
			{/each}
		</div>
	{/if}
</div>
