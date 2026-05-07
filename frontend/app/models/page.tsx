'use client';
import { useState, useEffect } from 'react';
import { api } from '@/lib/api';

export default function ModelsPage() {
  const [providers, setProviders] = useState<any[]>([]);
  const [form, setForm] = useState({ provider: 'ollama', base_url: 'http://localhost:11434', model_name: 'qwen2.5:14b', api_key: '' });
  const [testResult, setTestResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => { api.providers().then(setProviders).catch(() => {}); }, []);

  const handleAdd = async () => {
    setLoading(true);
    try {
      const p = await api.createProvider({
        ...form,
        api_key: form.api_key || undefined,
        config_json: { supports_tools: false, supports_vision: false },
      });
      setProviders(prev => [...prev, p]);
      setTestResult(null);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleTest = async () => {
    setLoading(true);
    try {
      const res = await api.testProvider(form);
      setTestResult(res);
    } catch (err: any) {
      setTestResult({ status: 'error', detail: err.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Model Providers</h1>

      {/* Add form */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-4">Add Provider</h2>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Provider</label>
            <select value={form.provider} onChange={e => setForm(f => ({...f, provider: e.target.value}))}
              className="w-full px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white">
              <option value="ollama">Ollama</option>
              <option value="openai">OpenAI Compatible</option>
              <option value="anthropic">Anthropic</option>
            </select>
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Base URL</label>
            <input value={form.base_url} onChange={e => setForm(f => ({...f, base_url: e.target.value}))}
              className="w-full px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Model Name</label>
            <input value={form.model_name} onChange={e => setForm(f => ({...f, model_name: e.target.value}))}
              className="w-full px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">API Key (optional)</label>
            <input type="password" value={form.api_key} onChange={e => setForm(f => ({...f, api_key: e.target.value}))}
              className="w-full px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white" />
          </div>
        </div>
        <div className="flex gap-2 mt-4">
          <button onClick={handleTest} disabled={loading}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded text-sm">
            Test Connection
          </button>
          <button onClick={handleAdd} disabled={loading}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm">
            Add Provider
          </button>
        </div>
        {testResult && (
          <div className={`mt-3 text-sm ${testResult.status === 'ok' ? 'text-green-400' : 'text-red-400'}`}>
            {testResult.status}: {testResult.detail}
          </div>
        )}
      </div>

      {/* Provider list */}
      <div className="space-y-3">
        {providers.map(p => (
          <div key={p.id} className="bg-[#1e293b] border border-[#475569] rounded-lg p-4">
            <div className="flex justify-between items-center">
              <div>
                <span className="font-medium">{p.provider}</span>
                <span className="text-gray-400 ml-2">/ {p.model_name}</span>
              </div>
              <span className={`text-xs px-2 py-1 rounded ${p.enabled ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'}`}>
                {p.enabled ? 'Enabled' : 'Disabled'}
              </span>
            </div>
            <p className="text-sm text-gray-500 mt-1">{p.base_url}</p>
          </div>
        ))}
        {providers.length === 0 && <p className="text-gray-500">No providers configured.</p>}
      </div>
    </div>
  );
}
