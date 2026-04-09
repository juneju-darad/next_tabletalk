// frontend/src/app/chat/page.tsx

'use client';

// React & animation imports
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { v4 as uuidv4 } from 'uuid';


// Prism: load on client to avoid TS typings/SSR issues
import 'prismjs/themes/prism-tomorrow.css';
type PrismStatic = typeof import('prismjs');
let PrismRef: PrismStatic | null = null;
async function ensurePrism(): Promise<PrismStatic | null> {
  if (typeof window === 'undefined') return null;
  if (!PrismRef) {
    const mod = await import('prismjs');
    PrismRef = (mod as unknown as PrismStatic);
    // @ts-expect-error prism-sql has no TypeScript declarations
    await import('prismjs/components/prism-sql');
  }
  return PrismRef;
}

// UI components
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Navbar } from '@/components/ui/navbar';
import { Sidebar, type ChatMeta } from '@/components/ui/sidebar';
import { Sparkles, Copy } from 'lucide-react';

// Auth, routing, API
import { getUser } from '@/lib/auth';
import { useRouter } from 'next/navigation';
import { processQuery } from '@/lib/api';

// Types for chat roles and message format
type Role = 'user' | 'assistant';
interface Message {
  id: string;
  role: Role;
  content: string;
  result?: Record<string, unknown>[]; // optional tabular result
}
interface Chat { id: string; title: string; messages: Message[]; updatedAt: number; pinned?: boolean; }
interface MinimalUser { name?: string; department?: string; }
interface ProcessResponse {
  sql?: string;
  explanation?: string;
  message?: string;
  raw?: string;
  error?: string;
  result?: unknown;
  table?: unknown[];
}

const CHAT_PREFIX = 'tabletalk:chat:';
const INDEX_KEY = 'tabletalk:chats';

// Load individual chat by ID
function loadChat(id: string): Chat | null {
  if (typeof window === 'undefined') return null;
  const raw = localStorage.getItem(CHAT_PREFIX + id);
  return raw ? (JSON.parse(raw) as Chat) : null;
}

// Save chat and update index metadata
function saveChat(chat: Chat) {
  localStorage.setItem(CHAT_PREFIX + chat.id, JSON.stringify(chat));
  const raw = localStorage.getItem(INDEX_KEY);
  const list = raw ? (JSON.parse(raw) as ChatMeta[]) : [];
  const next: ChatMeta[] = [
    { id: chat.id, title: chat.title, pinned: chat.pinned, updatedAt: chat.updatedAt },
    ...list.filter((c) => c.id !== chat.id),
  ];
  localStorage.setItem(INDEX_KEY, JSON.stringify(next));
}

// Main chat UI
export default function HomePage() {
  const router = useRouter();

  // Global state hooks
  const [user, setUser] = useState<MinimalUser | null>(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [chatId, setChatId] = useState<string>(() => uuidv4());
  const [messages, setMessages] = useState<Message[]>([
    {
      id: uuidv4(),
      role: 'assistant',
      content:
        "Hi! I'm your Data Warehouse assistant. Ask me about Redshift/PostgreSQL or write SQL to explore your data. I'll return the SQL + an explanation.",
    },
  ]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  // Auth check and load user info
  useEffect(() => {
    const u = getUser();
    if (!u) {
      router.replace('/login');
    } else {
      setUser(u);
      setLoadingUser(false);
    }
  }, [router]);

  // Save first chat only on mount
  useEffect(() => {
    const existing = localStorage.getItem(CHAT_PREFIX + chatId);
    if (!existing) {
      const initial: Chat = {
        id: chatId,
        title: 'New chat',
        messages,
        updatedAt: Date.now(),
      };
      saveChat(initial);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);


  // Reset chat after delete
  const onDeleted = (id: string) => {
    if (id === chatId) {
      setTimeout(() => {
        const newId = uuidv4();
        const initial: Chat = {
          id: newId,
          title: 'New chat',
          messages: [{ id: uuidv4(), role: 'assistant', content: "New session started. Ask a question or write SQL." }],
          updatedAt: Date.now(),
        };
        setChatId(newId);
        setMessages(initial.messages);
        saveChat(initial);
      }, 0);
    }
  };

  // Message send handler
  async function handleSend(e?: React.FormEvent) {
    e?.preventDefault();
    const text = input.trim();
    if (!text || sending) return;

    const userMsg: Message = { id: uuidv4(), role: 'user', content: text };
    const nextMsgs = [...messages, userMsg];
    setMessages(nextMsgs);
    setInput('');
    setSending(true);

    saveChat({ id: chatId, title: nextMsgs[1]?.content?.slice(0, 40) || 'New chat', messages: nextMsgs, updatedAt: Date.now() });

    try {
      try {
        const response = (await processQuery(text)) as ProcessResponse | undefined;
        const { sql, explanation, message, raw, error, result, table } = response ?? {};
        const finalResult: Record<string, unknown>[] =
          Array.isArray(table)
            ? (table as Record<string, unknown>[])
            : Array.isArray(result)
              ? (result as Record<string, unknown>[])
              : (result && typeof result === 'object' && 'rows' in (result as Record<string, unknown>)
                  ? ((result as { rows: Record<string, unknown>[] }).rows)
                  : []);
        console.log('[🔄 Raw Response]', response);
        console.log('[📊 Extracted Result]', finalResult);

        if (error && error.trim()) {
          const finalMsgs: Message[] = [...nextMsgs, {
            id: uuidv4(),
            role: 'assistant' as const,
            content: `❌ ${error.trim()}`,
          }];
          setMessages(finalMsgs);
          saveChat({
            id: chatId,
            title: finalMsgs[1]?.content?.slice(0, 40) || 'New chat',
            messages: finalMsgs,
            updatedAt: Date.now(),
          });
          return;
        }

        // Generate assistant message from response
        let assistantText = '⚠️ No response generated.';
        if (message?.trim()) {
          assistantText = message.trim();
        } else if (explanation?.trim()) {
          assistantText = explanation.trim();
        } else if (sql?.trim()) {
          assistantText = `\u0060\u0060\u0060sql\n${sql.trim()}\n\u0060\u0060\u0060`;
        } else if (raw?.trim()) {
          assistantText = raw.trim();
        }

        if (
          assistantText === '⚠️ No response generated.' &&
          !sql && !explanation && !message && !raw
        ) {
          assistantText = '🤖 No meaningful response generated. Try again or rephrase.';
        }

        // Store tabular data in a separate key if available
        const assistantMessage: Message = {
          id: uuidv4(),
          role: 'assistant',
          content: assistantText,
        };
        if (finalResult.length > 0) {
          assistantMessage.result = finalResult;
        }
        const finalMsgs = [...nextMsgs, assistantMessage];
        setMessages(finalMsgs);
        saveChat({
          id: chatId,
          title: finalMsgs[1]?.content?.slice(0, 40) || 'New chat',
          messages: finalMsgs,
          updatedAt: Date.now(),
        });
      } catch (err: unknown) {
        const errorMsg = err instanceof Error ? err.message : '❌ Failed to generate SQL. Try again.';
        const finalMsgs: Message[] = [...nextMsgs, { id: uuidv4(), role: 'assistant' as const, content: errorMsg }];
        setMessages(finalMsgs);
        saveChat({ id: chatId, title: finalMsgs[1]?.content?.slice(0, 40) || 'New chat', messages: finalMsgs, updatedAt: Date.now() });
      }
    } finally {
      setSending(false);
    }
  }

  const isInitial = messages.length === 1;

  if (loadingUser) return null;

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar name={user?.name ?? 'User'} department={user?.department ?? '—'} />
      <div className="flex h-[calc(100vh-64px)]">
        <Sidebar
          activeChatId={chatId}  // Pass current chat ID for highlighting
          onOpen={(id) => {
            const chat = loadChat(id);
            if (!chat) return;
            setChatId(chat.id);
            setMessages(chat.messages);
          }}
          onDeleted={onDeleted}
        />
        <main className="relative flex-1 h-full overflow-y-auto">
          {/* Background layers */}
          <div aria-hidden className="pointer-events-none fixed inset-0 -z-10">
            <div className="absolute inset-0 bg-[radial-gradient(900px_420px_at_20%_0%,rgba(59,130,246,0.07),transparent_55%),radial-gradient(700px_360px_at_85%_10%,rgba(16,185,129,0.06),transparent_55%),linear-gradient(180deg,#fafafa_0%,#f5f7fb_45%,#f1f5f9_100%)] dark:hidden" />
            <div className="absolute inset-0 hidden dark:block bg-[radial-gradient(1200px_600px_at_20%_-10%,rgba(14,165,233,0.18),transparent_60%),radial-gradient(900px_500px_at_85%_10%,rgba(16,185,129,0.16),transparent_55%),linear-gradient(180deg,#0A0F1C,40%,#081018)]" />
          </div>

          {/* Chat Window */}
          <div className={`mx-auto w-full max-w-3xl px-4 ${isInitial ? 'pt-[18vh]' : 'pt-8'} pb-28`}>
            <div className="rounded-2xl border border-slate-200/80 dark:border-white/10 bg-white/85 dark:bg-white/5 backdrop-blur-md p-4 sm:p-6 shadow-[0_10px_40px_-20px_rgba(2,6,23,0.20)] dark:shadow-[0_10px_30px_-15px_rgba(0,0,0,0.3)]">
              <div className="flex flex-col gap-4">
                {messages.map((m, idx) => {
                  const isUser = m.role === 'user';
                  const isWelcome = idx === 0 && m.role === 'assistant';
                  const isError = m.content.startsWith('❌');
                  const isWarning = m.content.startsWith('⚠️');
                  const isTable = Array.isArray(m.result) && m.result.length > 0;

                  // Define CodeBlock component inside map to use hook
                  function CodeBlock({
                    inline,
                    className,
                    children,
                    ...props
                  }: {
                    inline?: boolean;
                    className?: string;
                    children?: React.ReactNode;
                  }) {
                    const match = /language-(\w+)/.exec(className || '');
                    useEffect(() => {
                      void ensurePrism();
                    }, []);
                    const [copied, setCopied] = useState(false);

                    const handleCopy = () => {
                      navigator.clipboard.writeText(String(children));
                      setCopied(true);
                      setTimeout(() => setCopied(false), 1500);
                    };

                    return !inline && match ? (
                      <div className="relative group">
                        <button
                          onClick={handleCopy}
                          className="absolute top-2 right-2 z-10 bg-slate-800 text-white px-2 py-1 text-xs rounded hover:bg-slate-700 opacity-0 group-hover:opacity-100 transition"
                          title="Copy to clipboard"
                          type="button"
                        >
                          {copied ? 'Copied!' : <Copy size={14} />}
                        </button>
                        <pre className={`language-${match[1]} rounded-md bg-black/90 p-4 overflow-auto text-white text-sm`}>
                          <code
                            dangerouslySetInnerHTML={{
                              __html:
                                PrismRef && match && PrismRef.languages[match[1]]
                                  ? PrismRef.highlight(String(children), PrismRef.languages[match[1]], match[1])
                                  : String(children)
                            }}
                          />
                        </pre>
                      </div>
                    ) : (
                      <code className="bg-slate-200 dark:bg-slate-700 px-1 py-0.5 rounded text-[13px]" {...props}>
                        {children}
                      </code>
                    );
                  }

                  return (
                    <motion.div key={m.id} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.16 }} className={`flex ${isUser ? 'justify-end' : isWelcome ? 'justify-center' : 'justify-start'}`}>
                      <div className={[
                        'rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap',
                        isUser
                          ? 'max-w-[80%] text-white bg-gradient-to-r from-indigo-600 to-sky-600 shadow-md ring-1 ring-black/5'
                          : isWelcome
                            ? 'max-w-[85%] md:max-w-[70%] text-slate-800 dark:text-white/90 bg-white shadow-sm border border-slate-200 rounded-2xl dark:bg-white/10 dark:border-white/15'
                            : isError
                              ? 'max-w-[80%] bg-red-100 border border-red-300 text-red-800 dark:bg-red-950 dark:text-red-300 dark:border-red-800'
                              : isWarning
                                ? 'max-w-[80%] bg-yellow-50 border border-yellow-200 text-yellow-800 dark:bg-yellow-950 dark:text-yellow-200 dark:border-yellow-700'
                                : 'max-w-[80%] text-slate-800 bg-white border border-slate-200/80 shadow-sm dark:text-white/90 dark:bg-white/10 dark:border-white/15'
                      ].join(' ')}>
                        <div className="prose prose-sm dark:prose-invert max-w-none">
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            components={{
                              code: CodeBlock
                            }}
                          >
                            {m.content}
                          </ReactMarkdown>
                        </div>
                        {isTable && (
                          <div className="mt-3 overflow-x-auto text-xs">
                            <table className="min-w-full divide-y divide-gray-300 dark:divide-white/15">
                              <thead>
                                <tr>
                                  {Object.keys(m.result![0] as Record<string, unknown>).map((col: string) => (
                                    <th
                                      key={col}
                                      className="px-4 py-2 text-left text-xs font-semibold tracking-wider uppercase bg-slate-100 dark:bg-slate-900 text-slate-700 dark:text-slate-200 border-b border-slate-300 dark:border-slate-700"
                                    >
                                      {col}
                                    </th>
                                  ))}
                                </tr>
                              </thead>
                              <tbody>
                                {m.result!.map((row: Record<string, unknown>, rowIndex: number) => (
                                  <tr key={rowIndex} className="hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors">
                                    {Object.values(row as Record<string, unknown>).map((val, cellIndex) => (
                                      <td
                                        key={cellIndex}
                                        className="px-4 py-2 whitespace-nowrap text-sm text-slate-800 dark:text-slate-100 border-b border-slate-200 dark:border-slate-800"
                                      >
                                        {val !== null ? String(val) : 'NULL'}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </div>
                    </motion.div>
                  );
                })}

                {/* Loading indicator */}
                {sending && (
                  <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="inline-flex items-center gap-2 text-sm text-slate-600 dark:text-white/70">
                    <Sparkles className="animate-pulse" size={16} /> Thinking…
                  </motion.div>
                )}
                <div ref={bottomRef} />
              </div>
            </div>
          </div>

          {/* Input composer */}
          <form onSubmit={handleSend} className="sticky bottom-0">
            <div className="mx-auto w-full max-w-3xl px-4 pb-5 pt-3">
              <div className="relative">
                <div className="pointer-events-none absolute -inset-0.5 rounded-2xl opacity-50 blur bg-gradient-to-r from-indigo-500 via-sky-500 to-emerald-500 dark:opacity-60" />
                <div className="relative rounded-2xl bg-white border border-slate-200 p-2 dark:bg-[#0C111C] dark:border-white/10">
                  <div className="flex gap-2">
                    <Input value={input} onChange={(e) => setInput(e.target.value)} placeholder='Ask a question (e.g., "Top 10 customers by revenue last 30 days")' className="h-11 bg-transparent text-slate-900 placeholder:text-slate-500 dark:text-white dark:placeholder:text-white/40 focus-visible:ring-0 focus-visible:ring-offset-0" />
                    <Button type="submit" disabled={sending || !input.trim()} className="h-11 px-5 font-semibold bg-gradient-to-r from-indigo-600 via-sky-600 to-emerald-600 text-white shadow-md hover:opacity-90 ring-1 ring-black/10 dark:ring-white/15">
                      {sending ? 'Sending…' : 'Send'}
                    </Button>
                  </div>
                  <div className="mt-2 text-[11px] text-slate-500 dark:text-white/55">
                    Per-user & department checks enforced. DDL is blocked by design.
                  </div>
                </div>
              </div>
            </div>
          </form>
        </main>
      </div>
    </div>
  );
}