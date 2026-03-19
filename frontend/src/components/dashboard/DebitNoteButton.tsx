import { Button } from '@/components/ui/button'
import { FileWarning } from 'lucide-react'

interface DebitNoteButtonProps {
  inwardId: number
  debitAmount: number
  onGenerate: () => void
}

export function DebitNoteButton({ debitAmount, onGenerate }: DebitNoteButtonProps) {
  const formattedAmount = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
  }).format(debitAmount)

  return (
    <Button
      variant="destructive"
      size="sm"
      onClick={onGenerate}
      className="gap-2"
    >
      <FileWarning className="h-4 w-4" />
      Generate Debit Note ({formattedAmount})
    </Button>
  )
}
