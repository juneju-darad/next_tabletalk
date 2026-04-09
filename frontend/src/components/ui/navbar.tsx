'use client';

import { ThemeToggle } from '@/components/ui/theme-toggle';
import { User2, LogOut } from 'lucide-react';
import { Logo } from '@/components/ui/logo';
import { clearUser, getUser } from '@/lib/auth';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';

type Props = { name?: string; department?: string };

export function Navbar({ name, department }: Props) {
  const [n, setN] = useState(name ?? 'User');
  const [d, setD] = useState(department ?? '—');
  const [e, setE] = useState('');
  const router = useRouter();

  useEffect(() => {
    const u = getUser();
    if (u) {
      setN(u.name);
      setD(u.department);
      if (u.email) setE(u.email);
    }
  }, []);

  const onLogout = () => {
    clearUser();
    router.replace('/login');
  };

  return (
    <header
      className="sticky top-0 z-30 w-full h-16
                 border-b border-white/10
                 bg-white/70 dark:bg-[#0B0F1A]/70 backdrop-blur
                 shadow-[inset_0_-1px_0_rgba(255,255,255,0.04)]"
    >
      <div className="mx-auto max-w-7xl px-4 h-full flex items-center justify-between">
        <div className="leading-tight">
          <Logo size="lg" />
          <div
  className="mt-1 text-[13px] font-medium tracking-tight
             text-slate-600 dark:text-white/60"
            >
            Internal Data Warehouse assistant
            </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="hidden sm:flex flex-col items-end leading-tight text-xs">
            <div className="font-medium truncate max-w-[200px]">{n}</div>
            <div className="text-muted-foreground truncate max-w-[200px]">{d}</div>
            <div className="text-muted-foreground truncate max-w-[200px] text-[11px]">{e}</div>
          </div>
          <div className="hidden sm:flex h-8 w-8 items-center justify-center rounded-full
                          bg-gradient-to-br from-indigo-600 to-sky-600 text-white">
            <User2 size={16}/>
          </div>
          <ThemeToggle />
          <button
            onClick={onLogout}
            type="button"
            className="inline-flex items-center gap-1.5 text-xs rounded-full border px-3 py-1.5
                       border-white/15 hover:bg-white/5"
          >
            <LogOut size={14}/> Logout
          </button>
        </div>
      </div>
    </header>
  );
}