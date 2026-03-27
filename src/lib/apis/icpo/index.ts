/**
 * ICPO API client — talks to the ICPO FastAPI backend.
 * The backend runs on a separate port; we proxy through vite or use direct URL.
 */

// In dev, vite proxies /icpo-api/* → ICPO backend.
// In prod, nginx or similar handles this.
const ICPO_API_BASE = '/icpo-api/api';

async function icpoFetch(path: string, options: RequestInit = {}) {
	const url = `${ICPO_API_BASE}${path}`;
	const res = await fetch(url, {
		credentials: 'include',
		headers: {
			'Content-Type': 'application/json',
			...(options.headers || {}),
		},
		...options,
	});
	if (!res.ok) {
		const text = await res.text();
		let detail = text;
		try {
			const json = JSON.parse(text);
			detail = json.detail || text;
		} catch {}
		throw new Error(detail);
	}
	// Handle empty responses (204, etc.)
	const contentType = res.headers.get('content-type');
	if (contentType && contentType.includes('application/json')) {
		return res.json();
	}
	return res;
}

// ===== AUTH =====
export async function icpoLogin(email: string, password: string) {
	return icpoFetch('/auth/login', {
		method: 'POST',
		body: JSON.stringify({ email, password }),
	});
}

export async function icpoLogout() {
	return icpoFetch('/auth/logout', { method: 'POST' });
}

export async function icpoGetMe() {
	return icpoFetch('/auth/me');
}

// ===== DASHBOARD =====
export async function icpoGetDashboard() {
	return icpoFetch('/dashboard');
}

// ===== PROPOSALS =====
export async function icpoGetProposals(status?: string) {
	const qs = status ? `?status=${status}` : '';
	return icpoFetch(`/proposals${qs}`);
}

export async function icpoCreateProposal(data: Record<string, any>) {
	return icpoFetch('/proposals', {
		method: 'POST',
		body: JSON.stringify(data),
	});
}

export async function icpoGetProposal(id: number) {
	return icpoFetch(`/proposals/${id}`);
}

export async function icpoUpdateProposal(id: number, data: Record<string, any>) {
	return icpoFetch(`/proposals/${id}`, {
		method: 'PUT',
		body: JSON.stringify(data),
	});
}

export async function icpoChangeProposalStatus(id: number, status: string) {
	return icpoFetch(`/proposals/${id}/status`, {
		method: 'POST',
		body: JSON.stringify({ status }),
	});
}

export async function icpoDeleteProposal(id: number) {
	return icpoFetch(`/proposals/${id}`, { method: 'DELETE' });
}

// ===== DISCIPLINES =====
export async function icpoInviteDiscipline(proposalId: number, data: { office_id: number; discipline: string }) {
	return icpoFetch(`/proposals/${proposalId}/disciplines/invite`, {
		method: 'POST',
		body: JSON.stringify(data),
	});
}

export async function icpoGetDiscipline(sectionId: number) {
	return icpoFetch(`/disciplines/${sectionId}`);
}

export async function icpoAcceptDiscipline(sectionId: number) {
	return icpoFetch(`/disciplines/${sectionId}/accept`, { method: 'POST' });
}

export async function icpoDeclineDiscipline(sectionId: number) {
	return icpoFetch(`/disciplines/${sectionId}/decline`, { method: 'POST' });
}

export async function icpoSubmitDiscipline(sectionId: number) {
	return icpoFetch(`/disciplines/${sectionId}/submit`, { method: 'POST' });
}

export async function icpoSaveDisciplineScope(sectionId: number, items: any[]) {
	return icpoFetch(`/disciplines/${sectionId}/scope`, {
		method: 'POST',
		body: JSON.stringify({ items }),
	});
}

export async function icpoSaveDisciplineFee(sectionId: number, feeFormat: string, feeData: any) {
	return icpoFetch(`/disciplines/${sectionId}/fee`, {
		method: 'POST',
		body: JSON.stringify({ fee_format: feeFormat, fee_data: feeData }),
	});
}

export async function icpoSaveDisciplineExclusions(sectionId: number, exclusions: string[]) {
	return icpoFetch(`/disciplines/${sectionId}/exclusions`, {
		method: 'POST',
		body: JSON.stringify({ exclusions }),
	});
}

// ===== ICPOs =====
export async function icpoGenerateIcpos(proposalId: number) {
	return icpoFetch(`/proposals/${proposalId}/icpos/generate`, { method: 'POST' });
}

export async function icpoGetIcpos(proposalId: number) {
	return icpoFetch(`/proposals/${proposalId}/icpos`);
}

export async function icpoGetIcpo(icpoId: number) {
	return icpoFetch(`/icpo/${icpoId}`);
}

export async function icpoSignIcpo(icpoId: number, signedBy: string, signerTitle: string) {
	return icpoFetch(`/icpo/${icpoId}/sign`, {
		method: 'POST',
		body: JSON.stringify({ signed_by: signedBy, signer_title: signerTitle }),
	});
}

export async function icpoRejectIcpo(icpoId: number, signerNotes?: string) {
	return icpoFetch(`/icpo/${icpoId}/reject`, {
		method: 'POST',
		body: JSON.stringify({ signer_notes: signerNotes || '' }),
	});
}

// ===== NOTIFICATIONS =====
export async function icpoGetNotifications() {
	return icpoFetch('/notifications');
}

export async function icpoGetNotificationCount() {
	return icpoFetch('/notifications/count');
}

export async function icpoMarkNotificationRead(id: number) {
	return icpoFetch(`/notifications/${id}/read`, { method: 'POST' });
}

// ===== AUDIT =====
export async function icpoGetAuditLogs(proposalId: number) {
	return icpoFetch(`/proposals/${proposalId}/audit`);
}

// ===== ADMIN =====
export async function icpoGetOffices() {
	return icpoFetch('/offices');
}

export async function icpoCreateOffice(data: Record<string, any>) {
	return icpoFetch('/offices', { method: 'POST', body: JSON.stringify(data) });
}

export async function icpoUpdateOffice(id: number, data: Record<string, any>) {
	return icpoFetch(`/offices/${id}`, { method: 'PUT', body: JSON.stringify(data) });
}

export async function icpoDeleteOffice(id: number) {
	return icpoFetch(`/offices/${id}`, { method: 'DELETE' });
}

export async function icpoGetClients() {
	return icpoFetch('/clients');
}

export async function icpoCreateClient(name: string) {
	return icpoFetch('/clients', { method: 'POST', body: JSON.stringify({ name }) });
}

export async function icpoDeleteClient(id: number) {
	return icpoFetch(`/clients/${id}`, { method: 'DELETE' });
}

export async function icpoGetScopeLibrary(discipline?: string) {
	const qs = discipline ? `?discipline=${discipline}` : '';
	return icpoFetch(`/scope-library${qs}`);
}

export async function icpoCreateScope(data: Record<string, any>) {
	return icpoFetch('/scope-library', { method: 'POST', body: JSON.stringify(data) });
}

export async function icpoUpdateScope(id: number, data: Record<string, any>) {
	return icpoFetch(`/scope-library/${id}`, { method: 'PUT', body: JSON.stringify(data) });
}

export async function icpoDeleteScope(id: number) {
	return icpoFetch(`/scope-library/${id}`, { method: 'DELETE' });
}

export async function icpoGetUsers() {
	return icpoFetch('/users');
}

export function icpoExportDocxUrl(proposalId: number) {
	return `${ICPO_API_BASE}/proposals/${proposalId}/export/docx`;
}
