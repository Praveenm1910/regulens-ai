import { Search } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';
import type { SettingsSection } from '@/types/api';

export function SettingsSidebar({
  sections,
  activeId,
  search,
  onSearchChange,
  onSelect,
}: {
  sections: SettingsSection[];
  activeId: string | null;
  search: string;
  onSearchChange: (value: string) => void;
  onSelect: (sectionId: string) => void;
}) {
  return (
    <nav aria-label="Configuration sections" className="rounded-xl border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
      <div className="relative mb-3">
        <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
        <Input
          aria-label="Search settings"
          placeholder="Search settings…"
          className="pl-8"
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
        />
      </div>
      <div className="max-h-[540px] space-y-0.5 overflow-y-auto pr-1">
        {sections.length === 0 ? (
          <p className="px-2 py-6 text-center text-xs text-slate-500">No sections match your search.</p>
        ) : (
          sections.map((section) => (
            <button
              key={section.id}
              type="button"
              aria-current={activeId === section.id ? 'true' : undefined}
              onClick={() => onSelect(section.id)}
              className={cn(
                'flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-2 text-left text-xs font-medium transition-colors',
                activeId === section.id
                  ? 'bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800',
              )}
            >
              <span className="truncate">{section.label}</span>
              <Badge tone={activeId === section.id ? 'blue' : 'slate'}>{section.entries.length}</Badge>
            </button>
          ))
        )}
      </div>
    </nav>
  );
}
