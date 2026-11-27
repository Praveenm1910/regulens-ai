import { useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Eye, ShieldCheck, UploadCloud } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input } from '@/components/ui/input';
import { Dialog, Drawer, DialogSection, KeyValue, TableWrapper } from '@/components/ui/dialog';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { StatusBadge } from '@/components/common/StatusBadge';
import { AsyncContent } from '@/components/common/states';
import { formatDate } from '@/lib/utils';
import { useControl, useControls, useImportControls } from '../hooks/useControls';
import type { Control } from '@/types/api';

const schema = z.object({
  file: z.custom<FileList>((value) => value instanceof FileList && value.length > 0, 'Choose a CSV file'),
});
type ImportValues = z.infer<typeof schema>;

function ControlDrawer({ control, onClose }: { control: Control | null; onClose: () => void }) {
  const query = useControl(control?.id ?? null);
  const data = query.data ?? control;
  return (
    <Drawer open={control != null} onClose={onClose} title={data?.control_name ?? 'Control detail'}>
      <AsyncContent isLoading={query.isLoading} isError={query.isError} error={query.error} onRetry={() => void query.refetch()}>
        {data && (
          <>
            <DialogSection title="Control">
              <KeyValue label="Control ID" value={data.control_id ?? '—'} />
              <KeyValue label="Owner" value={data.owner_name ?? '—'} />
              <KeyValue label="Implementation" value={<StatusBadge status={data.implementation_status} kind="control" />} />
              <KeyValue label="Evidence reference" value={data.evidence_reference ?? '—'} />
              <KeyValue label="Last tested" value={formatDate(data.last_tested)} />
            </DialogSection>
            <DialogSection title="Description">
              <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm dark:bg-slate-800/50">
                {data.description ?? 'No description available.'}
              </p>
            </DialogSection>
          </>
        )}
      </AsyncContent>
    </Drawer>
  );
}

export function ControlsPage() {
  const query = useControls();
  const importMutation = useImportControls();
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<Control | null>(null);
  const form = useForm<ImportValues>({ resolver: zodResolver(schema) });

  const submit = async (values: ImportValues) => {
    await importMutation.mutateAsync(values.file[0]);
    form.reset();
    setOpen(false);
  };

  return (
    <>
      <PageHeader
        title="Controls"
        description="Implemented controls and their owners, used to evaluate regulatory gaps."
        actions={<Button size="sm" onClick={() => setOpen(true)}><UploadCloud className="h-3.5 w-3.5" /> Import CSV</Button>}
      />
      <Card>
        <AsyncContent
          isLoading={query.isLoading}
          isError={query.isError}
          error={query.error}
          onRetry={() => void query.refetch()}
          isEmpty={query.data?.length === 0}
          emptyTitle="No controls found"
          emptyDescription="Import a controls CSV to support gap analysis."
        >
          <TableWrapper>
            <Table>
              <THead>
                <TR><TH>Control</TH><TH>Control ID</TH><TH>Owner</TH><TH>Implementation</TH><TH>Evidence</TH><TH>Last tested</TH><TH className="text-right">Actions</TH></TR>
              </THead>
              <TBody>
                {query.data?.map((control) => (
                  <TR key={control.id}>
                    <TD>
                      <div className="flex items-center gap-2 font-medium text-slate-900 dark:text-slate-100">
                        <ShieldCheck className="h-4 w-4 text-slate-400" /> {control.control_name}
                      </div>
                    </TD>
                    <TD>{control.control_id ?? '—'}</TD>
                    <TD>{control.owner_name ?? '—'}</TD>
                    <TD><StatusBadge status={control.implementation_status} kind="control" /></TD>
                    <TD className="max-w-48 truncate text-xs">{control.evidence_reference ?? '—'}</TD>
                    <TD>{formatDate(control.last_tested)}</TD>
                    <TD className="text-right">
                      <Button variant="ghost" size="icon" aria-label={`View ${control.control_name}`} onClick={() => setSelected(control)}>
                        <Eye className="h-4 w-4" />
                      </Button>
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          </TableWrapper>
        </AsyncContent>
      </Card>

      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title="Import controls"
        description="Upload a CSV containing control identifiers, owners, and implementation status."
        footer={
          <>
            <Button variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
            <Button form="controls-import-form" type="submit" loading={importMutation.isPending}>Import</Button>
          </>
        }
      >
        <form id="controls-import-form" onSubmit={form.handleSubmit(submit)} className="space-y-4" noValidate>
          <Field label="Controls CSV" htmlFor="controls-file" error={form.formState.errors.file?.message}>
            <Input id="controls-file" type="file" accept=".csv" {...form.register('file')} />
          </Field>
        </form>
      </Dialog>
      <ControlDrawer control={selected} onClose={() => setSelected(null)} />
    </>
  );
}
