'use client';
import { useState } from 'react';
import { api } from '@/lib/api';

interface Props {
  confirmationId: string;
  description: string;
  onApproved: () => void;
  onRejected: () => void;
}

export function ConfirmationDialog({ confirmationId, description, onApproved, onRejected }: Props) {
  const [loading, setLoading] = useState(false);
  const [strongInput, setStrongInput] = useState('');

  const handleApprove = async () => {
    setLoading(true);
    try {
      await api.approveConfirmation(confirmationId);
      onApproved();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReject = async () => {
    setLoading(true);
    try {
      await api.rejectConfirmation(confirmationId);
      onRejected();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
      <div className="bg-[#1e293b] border border-[#475569] rounded-lg p-6 max-w-lg w-full mx-4">
        <h3 className="text-lg font-bold text-yellow-400 mb-4">Security Confirmation Required</h3>
        <div className="text-sm text-gray-300 mb-4 whitespace-pre-wrap">{description}</div>
        <div className="mb-4">
          <p className="text-xs text-gray-500 mb-2">Type "confirm" to approve this critical operation:</p>
          <input
            value={strongInput}
            onChange={e => setStrongInput(e.target.value)}
            placeholder='Type "confirm"'
            className="w-full px-3 py-2 bg-[#0f172a] border border-[#475569] rounded text-white text-sm"
          />
        </div>
        <div className="flex justify-end gap-3">
          <button
            onClick={handleReject}
            disabled={loading}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded text-sm"
          >
            Reject
          </button>
          <button
            onClick={handleApprove}
            disabled={loading || strongInput.toLowerCase() !== 'confirm'}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded text-sm disabled:opacity-50"
          >
            Approve
          </button>
        </div>
      </div>
    </div>
  );
}
