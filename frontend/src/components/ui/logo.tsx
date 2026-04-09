'use client';

import { motion } from 'framer-motion';

type Props = { size?: 'sm' | 'md' | 'lg' };

export function Logo({ size = 'md' }: Props) {
  const textSize =
    size === 'lg' ? 'text-[1.55rem]' : size === 'md' ? 'text-xl' : 'text-lg';
  const glyphBox =
    size === 'lg' ? 'h-9 w-9' : size === 'md' ? 'h-8 w-8' : 'h-7 w-7';

  return (
    <div className="flex items-center gap-2">
      {/* Rounded glyph with inner padding so it never touches edges */}
      <div className={`relative ${glyphBox} rounded-full p-[2px] bg-black/5 dark:bg-white/10`}>
        <div className="absolute inset-0 rounded-full shadow-[inset_0_1px_2px_rgba(255,255,255,0.12)]" />
        <motion.div
          className="h-full w-full rounded-full overflow-hidden"
          animate={{ rotate: 360 }}
          transition={{ repeat: Infinity, duration: 18, ease: 'linear' }}
        >
          <div className="h-full w-full rounded-full bg-gradient-to-br from-indigo-400 via-sky-400 to-emerald-400" />
          {/* soft glass */}
          <div className="absolute inset-0 rounded-full bg-white/30 dark:bg-white/10" />
        </motion.div>
      </div>

      {/* Rounded wordmark */}
      <div
        className={`${textSize} font-extrabold tracking-tight bg-clip-text text-transparent
                    [font-family:var(--font-logo)]
                    bg-gradient-to-r from-indigo-500 via-sky-400 to-emerald-400
                    dark:from-indigo-300 dark:via-sky-300 dark:to-emerald-300`}
      >
        TableTalk
      </div>
    </div>
  );
}