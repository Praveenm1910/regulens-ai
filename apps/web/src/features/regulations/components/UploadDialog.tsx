import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { UploadCloud } from 'lucide-react';
import { Dialog } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Field, Input, Select } from '@/components/ui/input';
import { DisclaimerBanner } from '@/components/common/states';
import { useUploadRegulation } from '../hooks/useRegulations';

const schema = z.object({
  file: z.custom<FileList>((value) => value instanceof FileList && value.length > 0, 'Choose a document to upload'),
  regulator: z.string().trim().max(200).optional(),
  document_title: z.string().trim().max(300).optional(),
  circular_number: z.string().trim().max(100).optional(),
  document_type: z.string().trim().max(100).optional(),
});

type UploadValues = z.infer<typeof schema>;

export function UploadDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const upload = useUploadRegulation();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<UploadValues>({ resolver: zodResolver(schema) });

  const submit = async (values: UploadValues) => {
    await upload.mutateAsync({
      file: values.file[0],
      metadata: {
        regulator: values.regulator,
        document_title: values.document_title,
        circular_number: values.circular_number,
        document_type: values.document_type,
      },
    });
    reset();
    onClose();
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Upload regulation"
      description="PDF, DOCX, or text documents are parsed into clauses."
      footer={
        <>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button form="upload-regulation-form" type="submit" loading={upload.isPending}>
            <UploadCloud className="h-4 w-4" /> Upload & process
          </Button>
        </>
      }
    >
      <form id="upload-regulation-form" onSubmit={handleSubmit(submit)} className="space-y-4" noValidate>
        <Field label="Document file" htmlFor="regulation-file" error={errors.file?.message}>
          <Input id="regulation-file" type="file" accept=".pdf,.docx,.doc,.txt" {...register('file')} />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Regulator" htmlFor="regulation-regulator">
            <Input id="regulation-regulator" placeholder="e.g. RBI" {...register('regulator')} />
          </Field>
          <Field label="Document title" htmlFor="regulation-title">
            <Input id="regulation-title" placeholder="Optional override" {...register('document_title')} />
          </Field>
          <Field label="Circular number" htmlFor="regulation-circular">
            <Input id="regulation-circular" placeholder="Optional" {...register('circular_number')} />
          </Field>
          <Field label="Document type" htmlFor="regulation-type">
            <Select id="regulation-type" defaultValue="" {...register('document_type')}>
              <option value="">Auto-detect</option>
              <option value="circular">Circular</option>
              <option value="notification">Notification</option>
              <option value="guideline">Guideline</option>
              <option value="act">Act</option>
            </Select>
          </Field>
        </div>
        <DisclaimerBanner>Metadata is optional; the pipeline attempts to detect these fields from the document.</DisclaimerBanner>
      </form>
    </Dialog>
  );
}
