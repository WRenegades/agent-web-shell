'use client';
import { useState, useEffect } from 'react';
import { api } from '@/lib/api';

export default function AdminPage() {
  const [users, setUsers] = useState<any[]>([]);
  const [status, setStatus] = useState<any>(null);
  const [form, setForm] = useState({ username: '', password: '', role: 'user' });

  useEffect(() => {
    api.adminUsers().then(setUsers).catch(() => {});
    api.systemStatus().then(setStatus).catch(() => {});
  }, []);

  const handleCreateUser = async () => {
    if (!form.username || !form.password) return;
    try {
      const user = await api.createUser(form);
      setUsers(prev => [...prev, user]);
      setForm({ username: '', password: '', role: 'user' });
    } catch (err: any) { alert(err.message); }
  };

  const handleToggleUser = async (userId: string, currentStatus: string) => {
    try {
      const newStatus = currentStatus === 'active' ? 'disabled' : 'active';
      const updated = await api.updateUser(userId, { status: newStatus });
      setUsers(prev => prev.map(u => u.id === userId ? updated : u));
    } catch (err: any) { alert(err.message); }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Admin Panel</h1>

      {/* System Status */}
      {status && (
        <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4 mb-6">
          <h2 className="font-semibold mb-3">System Status</h2>
          <div className="grid grid-cols-4 gap-4 text-center">
            <div><p className="text-2xl font-bold text-blue-400">{status.users}</p><p className="text-xs text-gray-500">Users</p></div>
            <div><p className="text-2xl font-bold text-green-400">{status.conversations}</p><p className="text-xs text-gray-500">Conversations</p></div>
            <div><p className="text-2xl font-bold text-yellow-400">{status.files}</p><p className="text-xs text-gray-500">Files</p></div>
            <div><p className="text-2xl font-bold text-purple-400">{status.audit_logs}</p><p className="text-xs text-gray-500">Audit Logs</p></div>
          </div>
        </div>
      )}

      {/* Create user */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-3">Create User</h2>
        <div className="flex gap-3">
          <input value={form.username} onChange={e => setForm(f => ({...f, username: e.target.value}))}
            placeholder="Username" className="flex-1 px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm" />
          <input type="password" value={form.password} onChange={e => setForm(f => ({...f, password: e.target.value}))}
            placeholder="Password" className="flex-1 px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm" />
          <select value={form.role} onChange={e => setForm(f => ({...f, role: e.target.value}))}
            className="px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm">
            <option value="user">User</option>
            <option value="admin">Admin</option>
          </select>
          <button onClick={handleCreateUser}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm">Create</button>
        </div>
      </div>

      {/* User list */}
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[#475569] text-gray-400">
              <th className="text-left p-3">Username</th>
              <th className="text-left p-3">Role</th>
              <th className="text-left p-3">Status</th>
              <th className="text-left p-3">Created</th>
              <th className="text-left p-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map(u => (
              <tr key={u.id} className="border-b border-[#475569] last:border-0">
                <td className="p-3">{u.username}</td>
                <td className="p-3"><span className={`text-xs px-2 py-1 rounded ${u.role === 'admin' ? 'bg-purple-900 text-purple-300' : 'bg-gray-700 text-gray-300'}`}>{u.role}</span></td>
                <td className="p-3"><span className={`text-xs px-2 py-1 rounded ${u.status === 'active' ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'}`}>{u.status}</span></td>
                <td className="p-3 text-xs text-gray-500">{new Date(u.created_at).toLocaleDateString()}</td>
                <td className="p-3">
                  <button onClick={() => handleToggleUser(u.id, u.status)}
                    className="text-xs text-blue-400 hover:text-blue-300">
                    {u.status === 'active' ? 'Disable' : 'Enable'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
