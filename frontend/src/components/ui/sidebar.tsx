'use client';

import { useEffect, useMemo, useState } from 'react';
import { Search, Star, Clock, Trash2 } from 'lucide-react';

export type ChatMeta = { id: string; title: string; pinned?: boolean; updatedAt: number };

const INDEX_KEY = 'tabletalk:chats';
const CHAT_PREFIX = 'tabletalk:chat:';

function loadChats(): ChatMeta[] {
  if (typeof window === 'undefined') return [];
  const raw = localStorage.getItem(INDEX_KEY);
  return raw ? (JSON.parse(raw) as ChatMeta[]) : [];
}
function saveChats(chats: ChatMeta[]) {
  localStorage.setItem(INDEX_KEY, JSON.stringify(chats));
}
function deleteChatRecords(id: string) {
  localStorage.removeItem(CHAT_PREFIX + id);
}

export function Sidebar({
  onOpen,
  onDeleted,
  activeChatId
}: {
  onOpen: (id: string) => void;
  onDeleted?: (id: string) => void;
  activeChatId?: string;
}) {
  const [q, setQ] = useState('');
  const [chats, setChats] = useState<ChatMeta[]>([]);

  useEffect(() => { setChats(loadChats()); }, []);

  const filtered = useMemo(() => {
    return chats
      .filter((c) => c.title.toLowerCase().includes(q.toLowerCase()))
      .sort((a, b) => Number(!!b.pinned) - Number(!!a.pinned) || b.updatedAt - a.updatedAt);
  }, [q, chats]);

  const togglePin = (id: string) => {
    setChats((prev) => {
      const next = prev.map((c) => (c.id === id ? { ...c, pinned: !c.pinned } : c));
      saveChats(next);
      return next;
    });
  };

  const deleteChat = (id: string) => {
    setChats((prev) => {
      const next = prev.filter((c) => c.id !== id);
      saveChats(next);
      deleteChatRecords(id);
      onDeleted?.(id);
      return next;
    });
  };

  return (
    <aside className="hidden md:flex md:w-72 shrink-0 h-full
                  border-r border-slate-200 dark:border-white/10
                  bg-white/80 dark:bg-black/30 backdrop-blur">
      <div className="w-full h-full p-3 flex flex-col gap-3">
        {/* New Chat Button */}
        {/* <button
          onClick={() => {
            const newId = `chat-${Date.now()}`;
            const initialChat = {
              id: newId,
              title: 'New chat',
              updatedAt: Date.now(),
            };
            const existingChats = loadChats();
            const updatedChats = [initialChat, ...existingChats];
            saveChats(updatedChats);
            onOpen(newId);
          }}
          className="w-full py-2 text-sm font-medium rounded-xl bg-gradient-to-r from-purple-900 to-indigo-900 text-white hover:opacity-80 transition"
        >
          + New Chat
        </button> */}
        {/* search (static) */}
        <div className="relative">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search history…"
            className="w-full rounded-xl border bg-white/70 dark:bg-zinc-900 px-8 py-2 text-sm
                       border-black/10 dark:border-white/10"
          />
          <Search size={14} className="absolute left-2.5 top-2.5 text-muted-foreground" />
        </div>

        {/* list (independent scroll) */}
        <div className="text-[11px] uppercase tracking-wider text-muted-foreground px-1 mt-2">Recent</div>
        <div className="flex-1 overflow-y-auto pr-1 space-y-1">
          {filtered.length === 0 && (
            <div className="text-xs text-muted-foreground px-2 py-6">No chats yet.</div>
          )}

          {filtered.map((c) => (
            <div
              key={c.id}
              className={`group w-full rounded-lg border px-2 py-2 ${
                c.id === activeChatId
                  ? 'bg-black/10 dark:bg-white/10 border-black/10 dark:border-white/10'
                  : 'border-transparent hover:border-black/10 dark:hover:border-white/10'
              }`}
            >
              <button onClick={() => onOpen(c.id)} className="w-full text-left" type="button">
                <div className="flex items-center gap-2">
                  <Clock size={14} className="text-muted-foreground" />
                  <div className="text-sm truncate flex-1">{c.title}</div>
                  <Star
                    size={14}
                    onClick={(e) => { e.stopPropagation(); togglePin(c.id); }}
                    className={`transition ${c.pinned ? 'text-yellow-500' : 'text-muted-foreground hover:text-yellow-500'}`}
                  />
                </div>
                <div className="text-[11px] text-muted-foreground mt-0.5">
                  {new Date(c.updatedAt).toLocaleString()}
                </div>
              </button>

              <button
                onClick={() => deleteChat(c.id)}
                className="opacity-0 group-hover:opacity-100 transition-opacity text-xs mt-1
                           inline-flex items-center gap-1.5 text-red-500 hover:text-red-600"
                type="button"
                aria-label="Delete chat"
                title="Delete chat"
              >
                <Trash2 size={14} /> Delete
              </button>
            </div>
          ))}
        </div>
      </div>
    </aside>
  );
}