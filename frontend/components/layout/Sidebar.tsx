'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

const navItems = [
  { href: '/chat', label: 'Chat', icon: ' ' },
  { href: '/models', label: 'Models', icon: ' ' },
  { href: '/knowledge-base', label: 'Knowledge Base', icon: ' ' },
  { href: '/memory', label: 'Memory', icon: ' ' },
  { href: '/mcp', label: 'MCP Tools', icon: ' ' },
  { href: '/logs', label: 'Logs', icon: ' ' },
  { href: '/admin', label: 'Admin', icon: ' ' },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-56 bg-[#1e293b] border-r border-[#475569] flex flex-col">
      <div className="p-4 border-b border-[#475569]">
        <h1 className="text-lg font-bold text-blue-400">Agent Web Shell</h1>
        <p className="text-xs text-gray-400">LAN Multi-User Agent</p>
      </div>
      <nav className="flex-1 p-2 space-y-1">
        {navItems.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-2 px-3 py-2 rounded text-sm ${
                active
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-300 hover:bg-[#334155]'
              }`}
            >
              <span>{item.icon}</span>
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>
      <div className="p-3 border-t border-[#475569]">
        <button
          onClick={() => {
            fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
            window.location.href = '/login';
          }}
          className="w-full text-left text-sm text-gray-400 hover:text-red-400 px-3 py-2"
        >
          Logout
        </button>
      </div>
    </aside>
  );
}
