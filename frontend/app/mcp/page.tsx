'use client';
import { useState, useEffect } from 'react';
import { api } from '@/lib/api';

export default function McpPage() {
  const [servers, setServers] = useState<any[]>([]);
  const [tools, setTools] = useState<any[]>([]);
  const [form, setForm] = useState({ name: '', command: '', args: '', risk_profile: 'medium' });

  useEffect(() => {
    api.mcpServers().then(setServers).catch(() => {});
    api.mcpTools().then(setTools).catch(() => {});
  }, []);

  const handleAdd = async () => {
    try {
      const server = await api.createMcpServer({
        name: form.name,
        command: form.command,
        args_json: form.args ? JSON.parse(form.args) : [],
        risk_profile: form.risk_profile,
        enabled: false,
      });
      setServers(prev => [...prev, server]);
      setForm({ name: '', command: '', args: '', risk_profile: 'medium' });
    } catch (err: any) { alert(err.message); }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">MCP Servers</h1>

      {/* Add form */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-3">Add MCP Server</h2>
        <div className="grid grid-cols-2 gap-3">
          <input value={form.name} onChange={e => setForm(f => ({...f, name: e.target.value}))}
            placeholder="Server name" className="px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm" />
          <input value={form.command} onChange={e => setForm(f => ({...f, command: e.target.value}))}
            placeholder="Command (e.g., npx)" className="px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm" />
          <input value={form.args} onChange={e => setForm(f => ({...f, args: e.target.value}))}
            placeholder='Args JSON (e.g., ["-y","@modelcontextprotocol/server-filesystem","/path"])'
            className="col-span-2 px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm" />
          <select value={form.risk_profile} onChange={e => setForm(f => ({...f, risk_profile: e.target.value}))}
            className="px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm">
            <option value="low">Low Risk</option>
            <option value="medium">Medium Risk</option>
            <option value="high">High Risk</option>
            <option value="critical">Critical Risk</option>
          </select>
          <button onClick={handleAdd}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm">Add Server</button>
        </div>
      </div>

      {/* Server list */}
      <div className="space-y-3 mb-6">
        {servers.map(s => (
          <div key={s.id} className="bg-[#1e293b] border border-[#475569] rounded-lg p-4">
            <div className="flex justify-between items-center">
              <span className="font-medium">{s.name}</span>
              <div className="flex gap-2">
                <span className={`text-xs px-2 py-1 rounded ${
                  s.risk_profile === 'critical' ? 'bg-red-900 text-red-300' :
                  s.risk_profile === 'high' ? 'bg-orange-900 text-orange-300' :
                  'bg-gray-700 text-gray-300'
                }`}>{s.risk_profile}</span>
                <span className={`text-xs px-2 py-1 rounded ${s.enabled ? 'bg-green-900 text-green-300' : 'bg-gray-700 text-gray-400'}`}>
                  {s.enabled ? 'Enabled' : 'Disabled'}
                </span>
              </div>
            </div>
            <p className="text-sm text-gray-500 mt-1 font-mono">{s.command} {(s.args_json || []).join(' ')}</p>
            {s.notes && <p className="text-xs text-gray-500 mt-1">{s.notes}</p>}
          </div>
        ))}
      </div>

      {/* Tools */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4">
        <h2 className="font-semibold mb-3">Available Tools</h2>
        {tools.map((group: any, i: number) => (
          <div key={i} className="mb-3">
            <p className="text-sm font-medium text-blue-400 mb-2">{group.server_name}</p>
            {group.tools?.map((t: any, j: number) => (
              <div key={j} className="flex justify-between py-1 text-sm border-b border-[#475569] last:border-0">
                <span className="font-mono">{t.name}</span>
                <span className={`text-xs ${
                  t.risk === 'critical' ? 'text-red-400' : t.risk === 'high' ? 'text-orange-400' : 'text-gray-400'
                }`}>{t.risk}</span>
              </div>
            ))}
          </div>
        ))}
        {tools.length === 0 && <p className="text-gray-500 text-sm">No tools available.</p>}
      </div>
    </div>
  );
}
