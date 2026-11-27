import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '@/lib/utils';

export function Table({ className, children, ...props }: HTMLAttributes<HTMLTableElement> & { children: ReactNode }) {
  return (
    <table className={cn('w-full min-w-[720px] border-collapse text-left text-sm', className)} {...props}>
      {children}
    </table>
  );
}

export function THead({ children, className }: { children: ReactNode; className?: string }) {
  return <thead className={cn('bg-slate-50 dark:bg-slate-800/50', className)}>{children}</thead>;
}

export function TH({ children, className, ...props }: HTMLAttributes<HTMLTableCellElement>) {
  return (
    <th
      className={cn('whitespace-nowrap px-4 py-2.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400', className)}
      {...props}
    >
      {children}
    </th>
  );
}

export function TBody({ children, className }: { children: ReactNode; className?: string }) {
  return <tbody className={cn('divide-y divide-slate-100 dark:divide-slate-800', className)}>{children}</tbody>;
}

export function TR({ children, className, ...props }: HTMLAttributes<HTMLTableRowElement>) {
  return (
    <tr className={cn('transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/40', className)} {...props}>
      {children}
    </tr>
  );
}

export function TD({ children, className, ...props }: HTMLAttributes<HTMLTableCellElement>) {
  return <td className={cn('px-4 py-3 align-top text-slate-700 dark:text-slate-300', className)} {...props}>{children}</td>;
}
