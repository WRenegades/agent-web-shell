'use client';
import { useState, useEffect } from 'react';
import { api } from '@/lib/api';

export default function MemoryPage() {
  const [memories, setMemories] = useState<any[]>([]);
  const [newContent, setNewContent] = useState('');
  const [newType, setNewType] = useState('preference');
  const [newSensitivity, setNewSensitivity] = useState('low');

  useEffect(() => { api.memories().then(setMemories).catch(() => {}); }, []);

  const handleAdd = async () => {
    if (!newContent.trim()) return;
    try {
      const m = await api.createMemory({ type: newType, content: newContent, sensitivity: newSensitivity });
      setMemories(prev => [m, ...prev]);
      setNewContent('');
    } catch (err: any) { alert(err.message); }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this memory?')) return;
    try {
      await api.deleteMemory(id);
      setMemories(prev => prev.filter(m => m.id !== id));
    } catch (err: any) { alert(err.message); }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Long-Term Memory</h1>

      {/* Add form */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-3">Add Memory</h2>
        <div className="grid grid-cols-2 gap-3 mb-3">
          <select value={newType} onChange={e => setNewType(e.target.value)}
            className="px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm">
            <option value="preference">Preference</option>
            <option value="fact">Fact</option>
            <option value="profile">Profile</option>
            <option value="procedure">Procedure</option>
            <option value="workflow">Workflow</option>
          </select>
          <select value={newSensitivity} onChange={e => setNewSensitivity(e.target.value)}
            className="px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm">
            <option value="low">Low Sensitivity</option>
            <option value="medium">Medium Sensitivity</option>
            <option value="high">High Sensitivity</option>
          </select>
        </div>
        <textarea value={newContent} onChange={e => setNewContent(e.target.value)}
          placeholder="Memory content..."
          className="w-full px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm h-20 mb-3" />
        <button onClick={handleAdd}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm">Add Memory</button>
      </div>

      {/* Memory list */}
      <div className="space-y-3">
        {memories.map(m => (
          <div key={m.id} className="bg-[#1e293b] border border-[#475569] rounded-lg p-4">
            <div className="flex justify-between items-start mb-2">
              <div className="flex gap-2">
                <span className="text-xs px-2 py-1 bg-blue-900 text-blue-300 rounded">{m.type}</span>
                <span className={`text-xs px-2 py-1 rounded ${
                  m.sensitivity === 'high' ? 'bg-red-900 text-red-300' :
                  m.sensitivity === 'medium' ? 'bg-yellow-900 text-yellow-300' :
                  'bg-green-900 text-green-300'
                }`}>{m.sensitivity}</span>
                {!m.user_confirmed && <span className="text-xs px-2 py-1 bg-orange-900 text-orange-300 rounded">Unconfirmed</span>}
              </div>
              <button onClick={() => handleDelete(m.id)} className="text-red-400 hover:text-red-300 text-sm">Delete</button>
            </div>
            <p className="text-sm text-gray-300">{m.content}</p>
            <p className="text-xs text-gray-500 mt-2">{new Date(m.created_at).toLocaleString()}</p>
          </div>
        ))}
        {memories.length === 0 && <p className="text-gray-500">No memories stored.</p>}
      </div>
    </div>
  );
}
