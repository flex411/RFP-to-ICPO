<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { icpoLogin } from '$lib/apis/icpo';

	const dispatch = createEventDispatcher();

	let email = '';
	let password = '';
	let error = '';
	let loading = false;

	async function handleSubmit() {
		error = '';
		loading = true;
		try {
			const result = await icpoLogin(email, password);
			dispatch('login', result.user);
		} catch (e: any) {
			error = e.message || 'Login failed';
		} finally {
			loading = false;
		}
	}
</script>

<div class="flex items-center justify-center w-full h-full bg-gray-50 dark:bg-gray-900">
	<div class="w-full max-w-md p-8 bg-white dark:bg-gray-800 rounded-2xl shadow-lg">
		<h1 class="text-2xl font-bold text-center mb-2 text-gray-800 dark:text-gray-100">RFP-to-ICPO</h1>
		<p class="text-sm text-center text-gray-500 dark:text-gray-400 mb-6">Sign in to your ICPO account</p>

		{#if error}
			<div class="mb-4 p-3 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-sm text-red-700 dark:text-red-300">
				{error}
			</div>
		{/if}

		<form on:submit|preventDefault={handleSubmit} class="space-y-4">
			<div>
				<label for="icpo-email" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Email</label>
				<input id="icpo-email" type="email" bind:value={email} required
					class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent" />
			</div>
			<div>
				<label for="icpo-password" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Password</label>
				<input id="icpo-password" type="password" bind:value={password} required
					class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent" />
			</div>
			<button type="submit" disabled={loading}
				class="w-full py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-medium rounded-lg transition">
				{loading ? 'Signing in...' : 'Sign In'}
			</button>
		</form>
	</div>
</div>
