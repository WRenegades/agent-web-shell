const API_BASE = '/api';

async function request(path: string, options: RequestInit = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...options.headers as any },
    ...options,
  });
  if (res.status === 401) {
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Request failed' }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

export const api = {
  // Auth
  login: (username: string, password: string) =>
    request('/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  me: () => request('/auth/me'),

  // Chat
  chat: (data: { message: string; conversation_id?: string; model_id?: string }) =>
    request('/chat', { method: 'POST', body: JSON.stringify(data) }),
  chatStream: async function* (data: { message: string; conversation_id?: string; model_id?: string }) {
    const res = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    const reader = res.body?.getReader();
    const decoder = new TextDecoder();
    if (!reader) return;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      const text = decoder.decode(value);
      for (const line of text.split('\n')) {
        if (line.startsWith('data: ')) {
          try { yield JSON.parse(line.slice(6)); } catch {}
        }
      }
    }
  },
  conversations: () => request('/chat/conversations'),
  messages: (id: string) => request(`/chat/conversations/${id}`),

  // Files
  uploadFiles: async (files: File[], conversation_id?: string) => {
    const form = new FormData();
    files.forEach(f => form.append('files', f));
    if (conversation_id) form.append('conversation_id', conversation_id);
    const res = await fetch(`${API_BASE}/files/upload`, {
      method: 'POST', credentials: 'include', body: form,
    });
    if (!res.ok) throw new Error('Upload failed');
    return res.json();
  },
  listFiles: (conversation_id?: string) =>
    request(`/files${conversation_id ? `?conversation_id=${conversation_id}` : ''}`),
  deleteFile: (id: string) => request(`/files/${id}`, { method: 'DELETE' }),

  // Models
  providers: () => request('/models/providers'),
  createProvider: (data: any) => request('/models/providers', { method: 'POST', body: JSON.stringify(data) }),
  testProvider: (data: any) => request('/models/test', { method: 'POST', body: JSON.stringify(data) }),
  availableModels: () => request('/models/available'),

  // Memory
  memories: (type?: string) => request(`/memory${type ? `?type=${type}` : ''}`),
  createMemory: (data: any) => request('/memory', { method: 'POST', body: JSON.stringify(data) }),
  updateMemory: (id: string, data: any) => request(`/memory/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  deleteMemory: (id: string) => request(`/memory/${id}`, { method: 'DELETE' }),

  // RAGFlow
  ragflowStatus: () => request('/ragflow/status'),
  ragflowSearch: (data: any) => request('/ragflow/search', { method: 'POST', body: JSON.stringify(data) }),
  ragflowDatasets: () => request('/ragflow/datasets'),
  ragflowCreateDataset: (data: any) => request('/ragflow/datasets', { method: 'POST', body: JSON.stringify(data) }),

  // MCP
  mcpServers: () => request('/mcp/servers'),
  createMcpServer: (data: any) => request('/mcp/servers', { method: 'POST', body: JSON.stringify(data) }),
  mcpTools: () => request('/mcp/tools'),
  mcpCall: (data: any) => request('/mcp/call', { method: 'POST', body: JSON.stringify(data) }),

  // Confirmations
  confirmations: (status?: string) => request(`/confirmations${status ? `?status=${status}` : ''}`),
  approveConfirmation: (id: string) => request(`/confirmations/${id}/approve`, { method: 'POST' }),
  rejectConfirmation: (id: string) => request(`/confirmations/${id}/reject`, { method: 'POST' }),

  // Logs
  logs: (params?: Record<string, string>) => {
    const qs = params ? '?' + new URLSearchParams(params).toString() : '';
    return request(`/logs${qs}`);
  },

  // Admin
  adminUsers: () => request('/admin/users'),
  createUser: (data: any) => request('/admin/users', { method: 'POST', body: JSON.stringify(data) }),
  updateUser: (id: string, data: any) => request(`/admin/users/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  systemStatus: () => request('/admin/system/status'),
};
