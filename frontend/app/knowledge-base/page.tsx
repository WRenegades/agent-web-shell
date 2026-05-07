'use client';
import { useState, useEffect } from 'react';
import { api } from '@/lib/api';

export default function KnowledgeBasePage() {
  const [status, setStatus] = useState<any>(null);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [newName, setNewName] = useState('');

  useEffect(() => {
    api.ragflowStatus().then(setStatus).catch(() => {});
    api.ragflowDatasets().then(setDatasets).catch(() => {});
  }, []);

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    try {
      const results = await api.ragflowSearch({ query: searchQuery });
      setSearchResults(results);
    } catch { setSearchResults([]); }
  };

  const handleCreateDataset = async () => {
    if (!newName.trim()) return;
    try {
      const ds = await api.ragflowCreateDataset({ name: newName });
      setDatasets(prev => [...prev, ds]);
      setNewName('');
    } catch (err: any) { alert(err.message); }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Knowledge Base (RAGFlow)</h1>

      {/* Status */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-2">RAGFlow Status</h2>
        <div className="flex items-center gap-2">
          <span className={`w-3 h-3 rounded-full ${status?.status === 'ok' ? 'bg-green-500' : 'bg-red-500'}`} />
          <span className="text-sm">{status?.status || 'Checking...'}</span>
          <span className="text-xs text-gray-500">{status?.url}</span>
        </div>
      </div>

      {/* Datasets */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-3">Datasets</h2>
        <div className="flex gap-2 mb-3">
          <input value={newName} onChange={e => setNewName(e.target.value)}
            placeholder="New dataset name"
            className="flex-1 px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm" />
          <button onClick={handleCreateDataset}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm">Create</button>
        </div>
        {datasets.map(d => (
          <div key={d.id} className="flex justify-between py-2 border-b border-[#475569] last:border-0">
            <span>{d.name}</span>
            <span className="text-xs text-gray-500">{d.scope}</span>
          </div>
        ))}
        {datasets.length === 0 && <p className="text-gray-500 text-sm">No datasets.</p>}
      </div>

      {/* Search test */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4">
        <h2 className="font-semibold mb-3">Search Test</h2>
        <div className="flex gap-2 mb-3">
          <input value={searchQuery} onChange={e => setSearchQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleSearch()}
            placeholder="Test search query..."
            className="flex-1 px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm" />
          <button onClick={handleSearch}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded text-sm">Search</button>
        </div>
        {searchResults.map((r, i) => (
          <div key={i} className="bg-[#0f172a] rounded p-3 mb-2 text-sm">
            <div className="flex justify-between mb-1">
              <span className="text-blue-400 font-mono">{r.citation_id}</span>
              <span className="text-gray-500">Score: {r.score?.toFixed(2)}</span>
            </div>
            <p className="text-gray-300 text-xs">{r.text?.substring(0, 200)}...</p>
            <p className="text-gray-500 text-xs mt-1">{r.file_name}</p>
          </div>
        ))}
        {searchResults.length === 0 && searchQuery && <p className="text-gray-500 text-sm">No results.</p>}
      </div>
    </div>
  );
}
