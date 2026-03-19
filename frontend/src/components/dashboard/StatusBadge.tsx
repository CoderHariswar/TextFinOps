import { Badge } from '@/components/ui/badge'
import type { InwardStatus } from '@/types'
import { Loader2 } from 'lucide-react'

interface StatusBadgeProps {
  status: InwardStatus
  shortagePercent?: number | null
}

export function StatusBadge({ status, shortagePercent }: StatusBadgeProps) {
  const getVariant = () => {
    switch (status) {
      case 'matched':
        return 'success'
      case 'shortage':
        return 'error'
      case 'processing':
        return 'processing'
      case 'pending':
        return 'warning'
      case 'error':
        return 'destructive'
      default:
        return 'secondary'
    }
  }

  const getLabel = () => {
    switch (status) {
      case 'matched':
        return 'Matched'
      case 'shortage':
        return shortagePercent ? `Shortage ${shortagePercent.toFixed(2)}%` : 'Shortage'
      case 'processing':
        return 'Processing'
      case 'pending':
        return 'Pending'
      case 'error':
        return 'Error'
      default:
        return status
    }
  }

  const isAnimated = status === 'processing' || status === 'pending'

  return (
    <Badge variant={getVariant()} className="gap-1.5">
      {isAnimated && <Loader2 className="h-3 w-3 animate-spin" />}
      {getLabel()}
    </Badge>
  )
}
