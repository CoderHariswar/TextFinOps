import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { StatusBadge } from './StatusBadge'
import { DebitNoteButton } from './DebitNoteButton'
import type { CottonInward } from '@/types'
import { formatDate, formatWeight, formatCurrency } from '@/lib/utils'
import { Eye, ChevronLeft, ChevronRight, Loader2 } from 'lucide-react'

interface DataTableProps {
  data: CottonInward[]
  isLoading: boolean
  page: number
  totalPages: number
  onPageChange: (page: number) => void
}

export function DataTable({ data, isLoading, page, totalPages, onPageChange }: DataTableProps) {
  const navigate = useNavigate()

  const handleGenerateDebitNote = (inward: CottonInward) => {
    // Navigate to detail page for debit note generation
    navigate(`/inward/${inward.id}?action=debit-note`)
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  if (data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <div className="rounded-full bg-muted p-4 mb-4">
          <svg
            className="h-8 w-8 text-muted-foreground"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"
            />
          </svg>
        </div>
        <h3 className="text-lg font-semibold">No records found</h3>
        <p className="text-muted-foreground mt-1">
          Create a new cotton inward to get started
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="rounded-lg border bg-card overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50">
              <TableHead className="font-semibold">Date</TableHead>
              <TableHead className="font-semibold">Truck No</TableHead>
              <TableHead className="font-semibold">Ginner Name</TableHead>
              <TableHead className="font-semibold text-right">Invoiced (kg)</TableHead>
              <TableHead className="font-semibold text-right">Received (kg)</TableHead>
              <TableHead className="font-semibold text-right">Shortage %</TableHead>
              <TableHead className="font-semibold">Status</TableHead>
              <TableHead className="font-semibold text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.map((inward) => (
              <TableRow
                key={inward.id}
                className="cursor-pointer hover:bg-muted/30 transition-colors"
                onClick={() => navigate(`/inward/${inward.id}`)}
              >
                <TableCell className="font-medium">
                  {formatDate(inward.invoice_date)}
                </TableCell>
                <TableCell>
                  <span className="font-mono text-xs bg-muted px-2 py-1 rounded">
                    {inward.truck_no}
                  </span>
                </TableCell>
                <TableCell className="max-w-[200px] truncate">
                  {inward.ginner_name}
                </TableCell>
                <TableCell className="text-right font-mono">
                  {formatWeight(inward.total_weight_invoiced, 1)}
                </TableCell>
                <TableCell className="text-right font-mono">
                  {inward.total_weight_received
                    ? formatWeight(inward.total_weight_received, 1)
                    : '—'}
                </TableCell>
                <TableCell className="text-right font-mono">
                  {inward.shortage_percent !== null ? (
                    <span
                      className={
                        inward.shortage_percent > 0.5
                          ? 'text-red-600 font-semibold'
                          : 'text-emerald-600'
                      }
                    >
                      {inward.shortage_percent.toFixed(2)}%
                    </span>
                  ) : (
                    '—'
                  )}
                </TableCell>
                <TableCell>
                  <StatusBadge
                    status={inward.status}
                    shortagePercent={inward.shortage_percent}
                  />
                </TableCell>
                <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                  <div className="flex items-center justify-end gap-2">
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => navigate(`/inward/${inward.id}`)}
                    >
                      <Eye className="h-4 w-4" />
                    </Button>
                    {inward.is_debit_required && inward.debit_amount && (
                      <DebitNoteButton
                        inwardId={inward.id}
                        debitAmount={inward.debit_amount}
                        onGenerate={() => handleGenerateDebitNote(inward)}
                      />
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-2">
          <p className="text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => onPageChange(page - 1)}
              disabled={page <= 1}
            >
              <ChevronLeft className="h-4 w-4 mr-1" />
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => onPageChange(page + 1)}
              disabled={page >= totalPages}
            >
              Next
              <ChevronRight className="h-4 w-4 ml-1" />
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
