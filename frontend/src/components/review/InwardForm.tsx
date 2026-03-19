import { useEffect, useState, useMemo } from 'react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { StatusBadge } from '@/components/dashboard/StatusBadge'
import { useUpdateCottonInward } from '@/hooks/useCottonInward'
import { useToast } from '@/components/ui/use-toast'
import type { CottonInward } from '@/types'
import { formatCurrency, KG_PER_CANDY, ALLOWABLE_LOSS_PERCENT } from '@/lib/utils'
import { AlertTriangle, Calculator, Check, Loader2, Save } from 'lucide-react'

interface InwardFormProps {
  inward: CottonInward
}

export function InwardForm({ inward }: InwardFormProps) {
  const { toast } = useToast()
  const updateMutation = useUpdateCottonInward()

  // Form state
  const [receivedWeight, setReceivedWeight] = useState<string>(
    inward.total_weight_received?.toString() || ''
  )
  const [remarks, setRemarks] = useState<string>(inward.remarks || '')

  // Update form when inward data changes (from polling)
  useEffect(() => {
    if (inward.total_weight_received) {
      setReceivedWeight(inward.total_weight_received.toString())
    }
    if (inward.remarks) {
      setRemarks(inward.remarks)
    }
  }, [inward])

  // Real-time calculation
  const calculation = useMemo(() => {
    const invoiced = inward.total_weight_invoiced
    const received = parseFloat(receivedWeight)

    if (!invoiced || !received || isNaN(received)) {
      return null
    }

    const shortage = invoiced - received
    const shortagePercent = (shortage / invoiced) * 100
    const allowableLoss = invoiced * (ALLOWABLE_LOSS_PERCENT / 100)
    
    let debitQty = 0
    let debitAmount = 0
    let isDebitRequired = false

    if (shortage > allowableLoss) {
      debitQty = shortage - allowableLoss
      const ratePerKg = inward.candy_rate / KG_PER_CANDY
      debitAmount = debitQty * ratePerKg
      isDebitRequired = true
    }

    return {
      shortage,
      shortagePercent,
      allowableLoss,
      debitQty,
      debitAmount,
      isDebitRequired,
      status: isDebitRequired ? 'shortage' : 'matched',
    }
  }, [inward.total_weight_invoiced, inward.candy_rate, receivedWeight])

  const handleSave = async () => {
    const received = parseFloat(receivedWeight)
    if (isNaN(received) || received <= 0) {
      toast({
        variant: 'destructive',
        title: 'Invalid Input',
        description: 'Please enter a valid received weight',
      })
      return
    }

    try {
      await updateMutation.mutateAsync({
        id: inward.id,
        data: {
          total_weight_received: received,
          remarks: remarks || undefined,
        },
      })

      toast({
        variant: 'success',
        title: 'Saved',
        description: 'Cotton inward updated successfully',
      })
    } catch (error) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'Failed to update cotton inward',
      })
    }
  }

  return (
    <div className="space-y-6 p-6 overflow-auto">
      {/* Header Info */}
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-xl font-semibold">{inward.ginner_name}</h2>
          <p className="text-sm text-muted-foreground">Invoice: {inward.invoice_no}</p>
        </div>
        <StatusBadge status={inward.status} shortagePercent={inward.shortage_percent} />
      </div>

      {/* Invoice Details Card */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Invoice Details</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label className="text-muted-foreground text-xs">Truck No</Label>
              <p className="font-mono font-medium">{inward.truck_no || '—'}</p>
            </div>
            <div>
              <Label className="text-muted-foreground text-xs">Invoice Date</Label>
              <p className="font-medium">{inward.invoice_date}</p>
            </div>
            <div>
              <Label className="text-muted-foreground text-xs">Bale Count</Label>
              <p className="font-medium">{inward.bale_count || '—'}</p>
            </div>
            <div>
              <Label className="text-muted-foreground text-xs">Micronaire (Mic)</Label>
              <p className="font-medium">{inward.micronaire_value || '—'}</p>
            </div>
          </div>
          
          <div className="pt-3 border-t">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label className="text-muted-foreground text-xs">Invoiced Weight</Label>
                <p className="text-2xl font-bold">
                  {inward.total_weight_invoiced.toLocaleString()} kg
                </p>
              </div>
              <div>
                <Label className="text-muted-foreground text-xs">Candy Rate</Label>
                <p className="text-xl font-semibold text-primary">
                  {formatCurrency(inward.candy_rate)}/Candy
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Received Weight Input */}
      <Card className="border-2 border-primary/20">
        <CardHeader className="pb-3">
          <CardTitle className="text-base flex items-center gap-2">
            <Calculator className="h-4 w-4" />
            Weighbridge Entry
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="received_weight">Received Weight (kg)</Label>
            <Input
              id="received_weight"
              type="number"
              step="0.001"
              value={receivedWeight}
              onChange={(e) => setReceivedWeight(e.target.value)}
              placeholder="Enter mill weighbridge reading"
              className="text-xl font-mono h-12"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="remarks">Remarks</Label>
            <Input
              id="remarks"
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              placeholder="Optional notes..."
            />
          </div>
        </CardContent>
      </Card>

      {/* Real-time Calculation Results */}
      {calculation && (
        <Card className={calculation.isDebitRequired ? 'border-red-300 bg-red-50' : 'border-emerald-300 bg-emerald-50'}>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              {calculation.isDebitRequired ? (
                <>
                  <AlertTriangle className="h-4 w-4 text-red-600" />
                  <span className="text-red-800">Debit Note Required</span>
                </>
              ) : (
                <>
                  <Check className="h-4 w-4 text-emerald-600" />
                  <span className="text-emerald-800">Within Tolerance</span>
                </>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-muted-foreground">Shortage</span>
                <p className="font-semibold">
                  {calculation.shortage.toFixed(3)} kg
                </p>
              </div>
              <div>
                <span className="text-muted-foreground">Shortage %</span>
                <p className={`font-semibold ${calculation.isDebitRequired ? 'text-red-700' : 'text-emerald-700'}`}>
                  {calculation.shortagePercent.toFixed(3)}%
                </p>
              </div>
              <div>
                <span className="text-muted-foreground">Allowable Loss (0.5%)</span>
                <p className="font-semibold">
                  {calculation.allowableLoss.toFixed(3)} kg
                </p>
              </div>
              <div>
                <span className="text-muted-foreground">Status</span>
                <Badge variant={calculation.isDebitRequired ? 'error' : 'success'} className="mt-1">
                  {calculation.isDebitRequired ? 'SHORTAGE' : 'MATCHED'}
                </Badge>
              </div>
            </div>

            {calculation.isDebitRequired && (
              <div className="mt-4 pt-4 border-t border-red-200">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <span className="text-muted-foreground text-sm">Debit Quantity</span>
                    <p className="text-lg font-bold text-red-700">
                      {calculation.debitQty.toFixed(3)} kg
                    </p>
                  </div>
                  <div>
                    <span className="text-muted-foreground text-sm">Debit Amount</span>
                    <p className="text-xl font-bold text-red-700">
                      {formatCurrency(calculation.debitAmount)}
                    </p>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Save Button */}
      <Button
        onClick={handleSave}
        disabled={updateMutation.isPending || !receivedWeight}
        className="w-full"
        size="lg"
      >
        {updateMutation.isPending ? (
          <Loader2 className="h-4 w-4 mr-2 animate-spin" />
        ) : (
          <Save className="h-4 w-4 mr-2" />
        )}
        Save & Update Status
      </Button>
    </div>
  )
}
