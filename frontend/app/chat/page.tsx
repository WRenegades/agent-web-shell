'use client';
import { useState, useRef, useEffect } from 'react';
import { api } from '@/lib/api';
import { ConfirmationDialog } from '@/components/confirmations/ConfirmationDialog';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  sources?: any[];
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [models, setModels] = useState<any[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [confirmation, setConfirmation] = useState<{ id: string; content: string } | null>(null);
  const [files, setFiles] = useState<any[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.availableModels().then(setModels).catch(() => {});
    api.conversations().then(() => {});
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setLoading(true);

    try {
      const res = await api.chat({
        message: userMsg,
        conversation_id: conversationId || undefined,
        model_id: selectedModel || undefined,
      });

      if (!conversationId) setConversationId(res.conversation_id);

      if (res.needs_confirmation) {
        setConfirmation({ id: res.confirmation_id, content: res.message });
        setMessages(prev => [...prev, { role: 'assistant', content: res.message }]);
      } else {
        setMessages(prev => [...prev, { role: 'assistant', content: res.message, sources: res.sources }]);
      }
    } catch (err: any) {
      setMessages(prev => [...prev, { role: 'assistant', content: `Error: ${err.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = e.target.files;
    if (!fileList?.length) return;
    try {
      const uploaded = await api.uploadFiles(Array.from(fileList), conversationId || undefined);
      setFiles(prev => [...prev, ...uploaded]);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `Uploaded ${uploaded.length} file(s): ${uploaded.map((f: any) => f.original_name).join(', ')}`,
      }]);
    } catch (err: any) {
      setMessages(prev => [...prev, { role: 'assistant', content: `Upload error: ${err.message}` }]);
    }
  };

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2 bg-[#1e293b] border-b border-[#475569]">
        <div className="flex items-center gap-3">
          <h2 className="font-semibold">Chat</h2>
          <select
            value={selectedModel}
            onChange={e => setSelectedModel(e.target.value)}
            className="text-sm bg-[#0f172a] border border-[#475569] rounded px-2 py-1 text-gray-300"
          >
            <option value="">Default Model</option>
            {models.map(m => (
              <option key={m.id} value={m.id}>{m.provider}/{m.model_name}</option>
            ))}
          </select>
        </div>
        <div className="flex items-center gap-2 text-sm text-gray-400">
          {files.length > 0 && <span>{files.length} file(s)</span>}
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-20">
            <p className="text-lg mb-2">Agent Web Shell</p>
            <p className="text-sm">Upload files, ask questions, or start a conversation.</p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[80%] rounded-lg px-4 py-2 ${
              msg.role === 'user'
                ? 'bg-blue-600 text-white'
                : 'bg-[#334155] text-gray-100'
            }`}>
              <div className="whitespace-pre-wrap text-sm">{msg.content}</div>
              {msg.sources && msg.sources.length > 0 && (
                <div className="mt-2 pt-2 border-t border-[#475569] text-xs text-gray-400">
                  <p className="font-medium mb-1">Sources:</p>
                  {msg.sources.map((s: any, j: number) => (
                    <p key={j}>
                      {s.type === 'ragflow' && `[${s.citation_id}] ${s.file_name || ''}`}
                      {s.type === 'memory' && `Memory: ${s.memory_id}`}
                      {s.type === 'user_upload' && `File: ${s.file_name}`}
                    </p>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-[#334155] rounded-lg px-4 py-2 text-gray-400 text-sm">Thinking...</div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="p-4 bg-[#1e293b] border-t border-[#475569]">
        <div className="flex items-center gap-2">
          <label className="cursor-pointer text-gray-400 hover:text-white px-2 py-2">

            <input type="file" multiple className="hidden" onChange={handleFileUpload} />
          </label>
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && !e.shiftKey && handleSend()}
            placeholder="Type a message..."
            className="flex-1 px-4 py-2 bg-[#0f172a] border border-[#475569] rounded-lg text-white focus:outline-none focus:border-blue-500"
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </div>

      {/* Confirmation Dialog */}
      {confirmation && (
        <ConfirmationDialog
          confirmationId={confirmation.id}
          description={confirmation.content}
          onApproved={() => {
            setConfirmation(null);
            setMessages(prev => [...prev, { role: 'assistant', content: 'Operation approved and executed.' }]);
          }}
          onRejected={() => {
            setConfirmation(null);
            setMessages(prev => [...prev, { role: 'assistant', content: 'Operation rejected by user.' }]);
          }}
        />
      )}
    </div>
  );
}
