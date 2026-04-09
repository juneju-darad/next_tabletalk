// // src/components/theme-toggle.tsx
// 'use client';

// import { useTheme } from 'next-themes';
// import { Moon, Sun } from 'lucide-react';
// import { useEffect, useState } from 'react';

// export function ThemeToggle() {
//   const { theme, setTheme, resolvedTheme } = useTheme();
//   const [mounted, setMounted] = useState(false);
//   useEffect(() => setMounted(true), []);
//   if (!mounted) return null;

//   const isDark = (theme ?? resolvedTheme) === 'dark';
//   return (
//     <button
//       onClick={() => setTheme(isDark ? 'light' : 'dark')}
//       className="inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium
//                  border border-black/10 dark:border-white/15
//                  bg-white/70 dark:bg-black/30 backdrop-blur hover:bg-white/90 dark:hover:bg-black/50
//                  transition"
//       aria-label="Toggle theme"
//     >
//       {isDark ? <Sun size={14}/> : <Moon size={14}/>}
//       {isDark ? 'Light' : 'Dark'}
//     </button>
//   );
// }



'use client';

import { useTheme } from 'next-themes';
import { Moon, Sun } from 'lucide-react';
import { useEffect, useState } from 'react';

export function ThemeToggle() {
  const { theme, setTheme, resolvedTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  if (!mounted) return null;

  const isDark = (theme ?? resolvedTheme) === 'dark';

  return (
    <button
      onClick={() => setTheme(isDark ? 'light' : 'dark')}
      className="inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium
                 border border-black/10 dark:border-white/15
                 bg-white/70 dark:bg-black/30 backdrop-blur hover:bg-white/90 dark:hover:bg-black/50
                 transition"
      aria-label="Toggle theme"
      type="button"
    >
      {isDark ? <Sun size={14}/> : <Moon size={14}/>}
      {isDark ? 'Light' : 'Dark'}
    </button>
  );
}