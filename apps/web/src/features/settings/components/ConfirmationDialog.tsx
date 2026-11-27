import { useState, type ReactNode } from 'react';
import { AlertTriangle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Dialog } from '@/components/ui/dialog';
import { Field, Textarea } from '@/components/ui/input';

export function ConfirmationDialog({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  destructive = false,
  reasonRequired = false,
  details,
  onCancel,
  onConfirm,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  destructive?: boolean;
  reasonRequired?: boolean;
  details?: ReactNode;
  onCancel: () => void;
  onConfirm: (reason: string) => void;
}) {
  const [reason, setReason] = useState('');

  const close = () => {
    setReason('');
    onCancel();
  };

  return (
    <Dialog
      open={open}
      onClose={close}
      title={title}
      description={description}
      size="md"
      footer={
        <>
          <Button type="button" variant="outline" onClick={close}>Cancel</Button>
          <Button
            type="button"
            variant={destructive ? 'danger' : 'primary'}
            disabled={reasonRequired && !reason.trim()}
            onClick={() => {
              onConfirm(reason.trim());
              setReason('');
            }}
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      <div className="flex items-start gap-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
        <span>This change is written to the audit trail and takes effect immediately.</span>
      </div>
      {details && <div className="mt-4 text-sm text-slate-700 dark:text-slate-300">{details}</div>}
      <div className="mt-4">
        <Field
          label={reasonRequired ? 'Reason (required)' : 'Reason (optional)'}
          htmlFor="confirmation-reason"
          hint="Recorded in configuration history and the audit log."
        >
          <Textarea
            id="confirmation-reason"
            rows={3}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            placeholder="Why is this change needed?"
          />
        </Field>
      </div>
    </Dialog>
  );
}
