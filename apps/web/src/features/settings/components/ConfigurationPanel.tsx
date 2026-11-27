import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, CheckCircle2, Info, RotateCcw, Save, Undo2 } from 'lucide-react';
import { AsyncContent, EmptyState } from '@/components/common/states';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { TableSkeleton } from '@/components/ui/skeleton';
import type { SettingEntry } from '@/types/api';
import {
  useAdminSettings,
  useResetSetting,
  useUpdateSetting,
  useValidateSetting,
} from '../hooks/useSettings';
import { settingKey, validateSettingValue, valuesEqual } from '../lib/settingValues';
import { ConfirmationDialog } from './ConfirmationDialog';
import { SettingControl } from './SettingControl';
import { SettingsSidebar } from './SettingsSidebar';

type Notice = { tone: 'success' | 'error' | 'info'; text: string } | null;

function NoticeBanner({ notice }: { notice: Notice }) {
  if (!notice) return null;
  const style =
    notice.tone === 'success'
      ? 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300'
      : notice.tone === 'error'
        ? 'border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300'
        : 'border-slate-200 bg-slate-50 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300';
  const Icon = notice.tone === 'success' ? CheckCircle2 : notice.tone === 'error' ? AlertCircle : Info;
  return (
    <div
      className={`mb-4 flex items-start gap-2 rounded-md border px-3 py-2 text-sm ${style}`}
      role={notice.tone === 'error' ? 'alert' : 'status'}
      data-testid={notice.tone === 'error' ? 'settings-error' : 'settings-success'}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{notice.text}</span>
    </div>
  );
}

export function ConfigurationPanel() {
  const settings = useAdminSettings();
  const validate = useValidateSetting();
  const update = useUpdateSetting();
  const reset = useResetSetting();
  const [search, setSearch] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draft, setDraft] = useState<Record<string, unknown>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice>(null);
  const [pendingSave, setPendingSave] = useState<{
    section: string;
    label: string;
    changed: SettingEntry[];
  } | null>(null);
  const [resetTarget, setResetTarget] = useState<SettingEntry | null>(null);

  const sections = useMemo(() => settings.data?.sections ?? [], [settings.data]);
  const filteredSections = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) return sections;
    return sections
      .map((section) => ({
        ...section,
        entries: section.entries.filter((entry) =>
          [section.label, entry.label, entry.key, entry.description]
            .join(' ')
            .toLowerCase()
            .includes(needle),
        ),
      }))
      .filter((section) => section.entries.length > 0);
  }, [sections, search]);

  const activeSection = filteredSections.find((section) => section.id === selectedId) ?? filteredSections[0] ?? null;

  useEffect(() => {
    const next: Record<string, unknown> = {};
    sections.forEach((section) =>
      section.entries.forEach((entry) => {
        next[settingKey(entry)] = entry.value;
      }),
    );
    setDraft(next);
    setErrors({});
  }, [sections]);

  const changedEntries = activeSection
    ? activeSection.entries.filter((entry) => {
        const id = settingKey(entry);
        return Object.prototype.hasOwnProperty.call(draft, id) && !valuesEqual(draft[id], entry.value);
      })
    : [];

  const setDraftValue = (entry: SettingEntry, value: unknown) => {
    const id = settingKey(entry);
    setDraft((current) => ({ ...current, [id]: value }));
    setErrors((current) => {
      if (!current[id]) return current;
      const next = { ...current };
      delete next[id];
      return next;
    });
  };

  const discard = () => {
    if (!activeSection) return;
    setDraft((current) => {
      const next = { ...current };
      activeSection.entries.forEach((entry) => {
        next[settingKey(entry)] = entry.value;
      });
      return next;
    });
    setErrors({});
    setNotice({ tone: 'info', text: 'Changes discarded.' });
  };

  const runValidation = async (entries: SettingEntry[]): Promise<boolean> => {
    const nextErrors: Record<string, string> = {};
    for (const entry of entries) {
      const value = draft[settingKey(entry)];
      const clientError = validateSettingValue(entry, value);
      if (clientError) {
        nextErrors[settingKey(entry)] = clientError;
        continue;
      }
      try {
        const result = await validate.mutateAsync({ section: entry.section, key: entry.key, value });
        if (!result.valid) nextErrors[settingKey(entry)] = result.message ?? 'This value is not valid.';
      } catch (error) {
        nextErrors[settingKey(entry)] = error instanceof Error ? error.message : 'Validation failed.';
      }
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      setNotice({ tone: 'error', text: 'Fix the highlighted values before saving.' });
      return false;
    }
    return true;
  };

  const performSave = async (entries: SettingEntry[], reason: string) => {
    if (!activeSection) return;
    try {
      for (const entry of entries) {
        await update.mutateAsync({
          section: entry.section,
          key: entry.key,
          payload: { value: draft[settingKey(entry)], reason: reason || undefined },
        });
      }
      setNotice({
        tone: 'success',
        text: `Saved ${entries.length} setting${entries.length === 1 ? '' : 's'} in ${activeSection.label}.`,
      });
      setPendingSave(null);
    } catch (error) {
      setNotice({ tone: 'error', text: error instanceof Error ? error.message : 'Unable to save settings.' });
      setPendingSave(null);
    }
  };

  const requestSave = async () => {
    setNotice(null);
    if (changedEntries.length === 0) {
      setNotice({ tone: 'info', text: 'No changes to save.' });
      return;
    }
    if (!(await runValidation(changedEntries))) return;
    if (!activeSection) return;
    if (changedEntries.some((entry) => entry.requires_confirmation)) {
      setPendingSave({ section: activeSection.id, label: activeSection.label, changed: changedEntries });
      return;
    }
    await performSave(changedEntries, '');
  };

  const performReset = async (reason: string) => {
    if (!resetTarget) return;
    try {
      await reset.mutateAsync({
        section: resetTarget.section,
        key: resetTarget.key,
        reason: reason || 'Reset to default',
      });
      setNotice({ tone: 'success', text: `${resetTarget.label} was reset to its default.` });
      setResetTarget(null);
    } catch (error) {
      setNotice({ tone: 'error', text: error instanceof Error ? error.message : 'Unable to reset this setting.' });
      setResetTarget(null);
    }
  };

  return (
    <>
      <NoticeBanner notice={notice} />
      <AsyncContent
        isLoading={settings.isLoading}
        isError={settings.isError}
        error={settings.error}
        onRetry={() => void settings.refetch()}
        skeleton={<TableSkeleton rows={8} columns={2} />}
      >
        {filteredSections.length === 0 ? (
          <EmptyState
            title="No settings found"
            description="Try a different search term. Secrets are included, but their values are never returned."
            action={<Button variant="outline" onClick={() => setSearch('')}>Clear search</Button>}
          />
        ) : (
          <div className="grid gap-4 lg:grid-cols-[230px_minmax(0,1fr)]">
            <SettingsSidebar
              sections={filteredSections}
              activeId={activeSection?.id ?? null}
              search={search}
              onSearchChange={setSearch}
              onSelect={setSelectedId}
            />
            {activeSection && (
              <Card data-testid={`settings-section-${activeSection.id}`}>
                <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-3">
                  <div>
                    <CardTitle className="text-base">{activeSection.label}</CardTitle>
                    <CardDescription>{activeSection.description}</CardDescription>
                  </div>
                  <Badge tone={changedEntries.length ? 'amber' : 'slate'}>
                    {changedEntries.length} unsaved
                  </Badge>
                </CardHeader>
                <CardContent className="space-y-3">
                  {activeSection.entries.map((entry) => (
                    <div key={settingKey(entry)} className="rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                      <SettingControl
                        entry={entry}
                        value={draft[settingKey(entry)]}
                        error={errors[settingKey(entry)]}
                        disabled={update.isPending || reset.isPending}
                        onChange={(value) => setDraftValue(entry, value)}
                      />
                      <div className="mt-2 flex justify-end">
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          data-testid={`reset-${settingKey(entry)}`}
                          disabled={!entry.resettable || entry.sensitive || update.isPending || reset.isPending}
                          onClick={() => setResetTarget(entry)}
                        >
                          <RotateCcw className="h-3.5 w-3.5" /> Reset to default
                        </Button>
                      </div>
                    </div>
                  ))}
                </CardContent>
                <CardFooter className="flex-wrap justify-between gap-2">
                  <p className="text-xs text-slate-500">Changes apply to live behaviour after saving.</p>
                  <div className="flex gap-2">
                    <Button type="button" variant="outline" size="sm" onClick={discard} disabled={changedEntries.length === 0}>
                      <Undo2 className="h-3.5 w-3.5" /> Cancel
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      data-testid="save-settings"
                      disabled={changedEntries.length === 0}
                      loading={validate.isPending || update.isPending}
                      onClick={() => void requestSave()}
                    >
                      <Save className="h-3.5 w-3.5" /> Save changes
                    </Button>
                  </div>
                </CardFooter>
              </Card>
            )}
          </div>
        )}
      </AsyncContent>

      <ConfirmationDialog
        open={Boolean(pendingSave)}
        title={`Save ${pendingSave?.label ?? 'settings'}`}
        description={`${pendingSave?.changed.length ?? 0} setting(s) require confirmation before they are applied.`}
        confirmLabel="Confirm save"
        reasonRequired
        details={
          <ul className="list-disc space-y-1 pl-5">
            {pendingSave?.changed.map((entry) => (
              <li key={settingKey(entry)}>{entry.label}</li>
            ))}
          </ul>
        }
        onCancel={() => setPendingSave(null)}
        onConfirm={(reason) => {
          if (pendingSave) void performSave(pendingSave.changed, reason);
        }}
      />

      <ConfirmationDialog
        open={Boolean(resetTarget)}
        title="Reset setting"
        description={`Reset ${resetTarget?.label ?? ''} to its catalog default?`}
        confirmLabel="Reset setting"
        destructive
        onCancel={() => setResetTarget(null)}
        onConfirm={(reason) => void performReset(reason)}
      />
    </>
  );
}
