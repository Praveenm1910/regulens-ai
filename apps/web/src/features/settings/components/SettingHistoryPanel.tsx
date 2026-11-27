import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { AsyncContent } from '@/components/common/states';
import { TableSkeleton } from '@/components/ui/skeleton';
import { formatDateTime } from '@/lib/utils';
import { useSettingHistory } from '../hooks/useSettings';
import { formatSettingValue } from '../lib/settingValues';

export function SettingHistoryPanel({ section }: { section?: string }) {
  const params = section ? { section } : {};
  const history = useSettingHistory(params);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Configuration change history</CardTitle>
        <CardDescription>
          Versioned audit of administrative setting changes{section ? ` in ${section}` : ' across all sections'}.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <AsyncContent
          isLoading={history.isLoading}
          isError={history.isError}
          error={history.error}
          isEmpty={history.data?.length === 0}
          emptyTitle="No configuration changes yet"
          emptyDescription="Saved setting updates and resets will appear here."
          onRetry={() => void history.refetch()}
          skeleton={<TableSkeleton rows={5} columns={5} />}
        >
          <div className="overflow-x-auto">
            <Table>
              <THead>
                <TR>
                  <TH>Setting</TH>
                  <TH>Version</TH>
                  <TH>Previous</TH>
                  <TH>New</TH>
                  <TH>Changed by</TH>
                  <TH>Reason</TH>
                  <TH>When</TH>
                </TR>
              </THead>
              <TBody>
                {history.data?.map((item) => (
                  <TR key={item.id}>
                    <TD className="font-medium">{`${item.section}.${item.key}`}</TD>
                    <TD>v{item.version}</TD>
                    <TD className="max-w-[180px] truncate">{formatSettingValue(item.old_value)}</TD>
                    <TD className="max-w-[180px] truncate">{formatSettingValue(item.new_value)}</TD>
                    <TD>{item.changed_by ?? 'System'}</TD>
                    <TD className="max-w-[200px] truncate">{item.reason ?? '—'}</TD>
                    <TD>{formatDateTime(item.created_at)}</TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          </div>
        </AsyncContent>
      </CardContent>
    </Card>
  );
}
