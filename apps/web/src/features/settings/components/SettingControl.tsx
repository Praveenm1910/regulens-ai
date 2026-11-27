import { Plus, Trash2 } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Field, Input, Select, Textarea } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import type { SettingEntry } from '@/types/api';

interface SettingControlProps {
  entry: SettingEntry;
  value: unknown;
  error?: string;
  disabled?: boolean;
  onChange: (value: unknown) => void;
}

function ListEditor({
  entry,
  values,
  disabled,
  onChange,
}: {
  entry: SettingEntry;
  values: string[];
  disabled?: boolean;
  onChange: (values: string[]) => void;
}) {
  return (
    <div className="space-y-2">
      {values.map((value, index) => (
        <div className="flex items-center gap-2" key={`${entry.key}-${index}`}>
          <Input
            aria-label={`${entry.label} value ${index + 1}`}
            value={value}
            disabled={disabled}
            onChange={(event) => {
              const next = [...values];
              next[index] = event.target.value;
              onChange(next);
            }}
          />
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label={`Remove ${entry.label} value ${index + 1}`}
            disabled={disabled || values.length === 1}
            onClick={() => onChange(values.filter((_, position) => position !== index))}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      ))}
      <Button
        type="button"
        variant="outline"
        size="sm"
        disabled={disabled}
        onClick={() => onChange([...values, ''])}
      >
        <Plus className="h-3.5 w-3.5" /> Add value
      </Button>
    </div>
  );
}

export function SettingControl({ entry, value, error, disabled, onChange }: SettingControlProps) {
  const id = `setting-${entry.section}-${entry.key}`;
  const controlDisabled = disabled || entry.sensitive;

  if (entry.type === 'boolean') {
    return (
      <div className="flex items-center justify-between gap-4 rounded-lg border border-slate-200 px-3 py-2.5 dark:border-slate-700">
        <div className="min-w-0">
          <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{entry.label}</p>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{entry.description}</p>
          {error && <p className="mt-1 text-xs text-red-600 dark:text-red-400" role="alert">{error}</p>}
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <span className="text-xs text-slate-500">{value ? 'Enabled' : 'Disabled'}</span>
          <Switch
            checked={Boolean(value)}
            disabled={controlDisabled}
            label={entry.label}
            onCheckedChange={(checked) => onChange(checked)}
          />
        </div>
      </div>
    );
  }

  return (
    <Field label={entry.label} htmlFor={id} error={error} hint={entry.description}>
      {entry.type === 'select' ? (
        <Select
          id={id}
          value={String(value ?? '')}
          disabled={controlDisabled}
          onChange={(event) => onChange(event.target.value)}
        >
          {entry.options.map((option) => (
            <option key={String(option.value)} value={String(option.value)}>
              {option.label}
            </option>
          ))}
        </Select>
      ) : entry.type === 'number' || entry.type === 'integer' ? (
        <Input
          id={id}
          type="number"
          min={entry.min ?? undefined}
          max={entry.max ?? undefined}
          step={entry.step ?? (entry.type === 'integer' ? 1 : 'any')}
          value={value == null ? '' : String(value)}
          disabled={controlDisabled}
          onChange={(event) => {
            const raw = event.target.value;
            if (raw === '') {
              onChange('');
              return;
            }
            const parsed = Number(raw);
            onChange(Number.isFinite(parsed) ? parsed : raw);
          }}
        />
      ) : entry.type === 'textarea' || entry.type === 'json' ? (
        <Textarea
          id={id}
          rows={entry.type === 'json' ? 6 : 3}
          value={String(value ?? '')}
          disabled={controlDisabled}
          onChange={(event) => onChange(event.target.value)}
        />
      ) : entry.type === 'list' ? (
        <ListEditor
          entry={entry}
          values={Array.isArray(value) ? value.map(String) : []}
          disabled={controlDisabled}
          onChange={onChange}
        />
      ) : (
        <Input
          id={id}
          type={entry.sensitive ? 'password' : 'text'}
          value={entry.sensitive ? (entry.configured ? '********' : '') : String(value ?? '')}
          disabled={controlDisabled}
          readOnly={entry.sensitive}
          autoComplete={entry.sensitive ? 'off' : undefined}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
      {entry.sensitive && (
        <div className="flex items-center gap-2 pt-1">
          <Badge tone="amber">Environment managed</Badge>
          <span className="text-xs text-slate-500">
            {entry.configured ? 'A value is configured; it is never returned by the API.' : 'No value is configured.'}
          </span>
        </div>
      )}
    </Field>
  );
}
