import { useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Eye, FileText, UploadCloud } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input } from '@/components/ui/input';
import { Dialog, Drawer, DialogSection, KeyValue, TableWrapper } from '@/components/ui/dialog';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { StatusBadge } from '@/components/common/StatusBadge';
import { AsyncContent, DisclaimerBanner } from '@/components/common/states';
import { formatDate } from '@/lib/utils';
import { usePolicies, usePolicy, useUploadPolicy } from '../hooks/usePolicies';
import type { Policy } from '@/types/api';

const schema = z.object({
  file: z.custom<FileList>((value) => value instanceof FileList && value.length > 0, 'Choose a policy document'),
});
type UploadValues = z.infer<typeof schema>;

function PolicyDrawer({ policy, onClose }: { policy: Policy | null; onClose: () => void }) {
  const query = usePolicy(policy?.id ?? null);
  const data = query.data ?? policy;
  return (
    <Drawer open={policy != null} onClose={onClose} title={data?.policy_name ?? 'Policy detail'}>
      <AsyncContent isLoading={query.isLoading} isError={query.isError} error={query.error} onRetry={() => void query.refetch()}>
        {data && (
          <>
            <DialogSection title="Metadata">
              <KeyValue label="Version" value={data.version ?? '—'} />
              <KeyValue label="Section reference" value={data.section_reference ?? '—'} />
              <KeyValue label="Owner" value={data.owner ?? '—'} />
              <KeyValue label="Effective date" value={formatDate(data.effective_date)} />
              <KeyValue label="Review date" value={formatDate(data.review_date)} />
              <KeyValue label="Status" value={<StatusBadge status={data.status} kind="general" />} />
            </DialogSection>
            <DialogSection title="Content">
              <pre className="prose-document font-sans text-xs">{data.content ?? 'No content available.'}</pre>
            </DialogSection>
          </>
        )}
      </AsyncContent>
    </Drawer>
  );
}

export function PoliciesPage() {
  const query = usePolicies();
  const upload = useUploadPolicy();
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<Policy | null>(null);
  const form = useForm<UploadValues>({ resolver: zodResolver(schema) });

  const submit = async (values: UploadValues) => {
    await upload.mutateAsync(values.file[0]);
    form.reset();
    setOpen(false);
  };

  return (
    <>
      <PageHeader
        title="Policies"
        description="Internal policies used as the control baseline for gap analysis."
        actions={<Button size="sm" onClick={() => setOpen(true)}><UploadCloud className="h-3.5 w-3.5" /> Upload policy</Button>}
      />
      <Card>
        <AsyncContent
          isLoading={query.isLoading}
          isError={query.isError}
          error={query.error}
          onRetry={() => void query.refetch()}
          isEmpty={query.data?.length === 0}
          emptyTitle="No policies uploaded"
          emptyDescription="Upload an internal policy to enable mapping and gap analysis."
        >
          <TableWrapper>
            <Table>
              <THead>
                <TR><TH>Policy</TH><TH>Version</TH><TH>Section</TH><TH>Owner</TH><TH>Effective</TH><TH>Review</TH><TH>Status</TH><TH className="text-right">Actions</TH></TR>
              </THead>
              <TBody>
                {query.data?.map((policy) => (
                  <TR key={policy.id}>
                    <TD>
                      <div className="flex items-center gap-2 font-medium text-slate-900 dark:text-slate-100">
                        <FileText className="h-4 w-4 text-slate-400" /> {policy.policy_name}
                      </div>
                    </TD>
                    <TD>{policy.version ?? '—'}</TD>
                    <TD>{policy.section_reference ?? '—'}</TD>
                    <TD>{policy.owner ?? '—'}</TD>
                    <TD>{formatDate(policy.effective_date)}</TD>
                    <TD>{formatDate(policy.review_date)}</TD>
                    <TD><Badge tone={policy.status === 'ACTIVE' ? 'green' : 'slate'}>{policy.status}</Badge></TD>
                    <TD className="text-right">
                      <Button variant="ghost" size="icon" aria-label={`View ${policy.policy_name}`} onClick={() => setSelected(policy)}>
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
        title="Upload policy"
        description="Text, PDF, or DOCX policy documents are parsed into searchable sections."
        footer={
          <>
            <Button variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
            <Button form="policy-upload-form" type="submit" loading={upload.isPending}>Upload</Button>
          </>
        }
      >
        <form id="policy-upload-form" onSubmit={form.handleSubmit(submit)} className="space-y-4" noValidate>
          <Field label="Policy document" htmlFor="policy-file" error={form.formState.errors.file?.message}>
            <Input id="policy-file" type="file" accept=".pdf,.docx,.doc,.txt" {...form.register('file')} />
          </Field>
          <DisclaimerBanner>Uploaded documents are synthetic demonstration artifacts and are not legal policy.</DisclaimerBanner>
        </form>
      </Dialog>
      <PolicyDrawer policy={selected} onClose={() => setSelected(null)} />
    </>
  );
}
