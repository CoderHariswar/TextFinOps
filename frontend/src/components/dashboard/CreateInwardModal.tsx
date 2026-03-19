import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useCreateCottonInward, useUploadDocument } from '@/hooks/useCottonInward'
import { useToast } from '@/components/ui/use-toast'
import { FileUp, Loader2, Upload } from 'lucide-react'

interface CreateInwardModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function CreateInwardModal({ open, onOpenChange }: CreateInwardModalProps) {
  const { toast } = useToast()
  const createMutation = useCreateCottonInward()
  const uploadMutation = useUploadDocument()
  
  const [formData, setFormData] = useState({
    ginner_name: '',
    invoice_no: '',
    truck_no: '',
    invoice_date: new Date().toISOString().split('T')[0],
    total_weight_invoiced: '',
    candy_rate: '',
    bale_count: '',
    remarks: '',
  })
  
  const [invoiceFile, setInvoiceFile] = useState<File | null>(null)
  const [weighbridgeFile, setWeighbridgeFile] = useState<File | null>(null)

  const onInvoiceDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setInvoiceFile(acceptedFiles[0])
    }
  }, [])

  const onWeighbridgeDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setWeighbridgeFile(acceptedFiles[0])
    }
  }, [])

  const invoiceDropzone = useDropzone({
    onDrop: onInvoiceDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'image/*': ['.png', '.jpg', '.jpeg'],
    },
    maxFiles: 1,
  })

  const weighbridgeDropzone = useDropzone({
    onDrop: onWeighbridgeDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'image/*': ['.png', '.jpg', '.jpeg'],
    },
    maxFiles: 1,
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!formData.ginner_name || !formData.invoice_no || !formData.total_weight_invoiced || !formData.candy_rate) {
      toast({
        variant: 'destructive',
        title: 'Validation Error',
        description: 'Please fill in all required fields',
      })
      return
    }

    try {
      // Create the cotton inward record
      const inward = await createMutation.mutateAsync({
        ginner_name: formData.ginner_name,
        invoice_no: formData.invoice_no,
        truck_no: formData.truck_no,
        invoice_date: formData.invoice_date,
        total_weight_invoiced: parseFloat(formData.total_weight_invoiced),
        candy_rate: parseFloat(formData.candy_rate),
        bale_count: formData.bale_count ? parseInt(formData.bale_count) : undefined,
        remarks: formData.remarks || undefined,
      })

      // Upload invoice file if provided
      if (invoiceFile) {
        await uploadMutation.mutateAsync({
          file: invoiceFile,
          cottonInwardId: inward.id,
          documentType: 'invoice',
        })
      }

      // Upload weighbridge file if provided
      if (weighbridgeFile) {
        await uploadMutation.mutateAsync({
          file: weighbridgeFile,
          cottonInwardId: inward.id,
          documentType: 'weighbridge',
        })
      }

      toast({
        variant: 'success',
        title: 'Success',
        description: 'Cotton inward created successfully. OCR processing started.',
      })

      // Reset form
      setFormData({
        ginner_name: '',
        invoice_no: '',
        truck_no: '',
        invoice_date: new Date().toISOString().split('T')[0],
        total_weight_invoiced: '',
        candy_rate: '',
        bale_count: '',
        remarks: '',
      })
      setInvoiceFile(null)
      setWeighbridgeFile(null)
      onOpenChange(false)
    } catch (error) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'Failed to create cotton inward',
      })
    }
  }

  const isLoading = createMutation.isPending || uploadMutation.isPending

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>New Cotton Inward</DialogTitle>
          <DialogDescription>
            Enter the details from the supplier invoice or upload documents for OCR processing.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Basic Info */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="ginner_name">Ginner Name *</Label>
              <Input
                id="ginner_name"
                value={formData.ginner_name}
                onChange={(e) => setFormData({ ...formData, ginner_name: e.target.value })}
                placeholder="Enter supplier name"
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="invoice_no">Invoice No *</Label>
              <Input
                id="invoice_no"
                value={formData.invoice_no}
                onChange={(e) => setFormData({ ...formData, invoice_no: e.target.value })}
                placeholder="e.g., INV-2026-001"
                required
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="truck_no">Truck No</Label>
              <Input
                id="truck_no"
                value={formData.truck_no}
                onChange={(e) => setFormData({ ...formData, truck_no: e.target.value })}
                placeholder="e.g., TN01AB1234"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="invoice_date">Invoice Date</Label>
              <Input
                id="invoice_date"
                type="date"
                value={formData.invoice_date}
                onChange={(e) => setFormData({ ...formData, invoice_date: e.target.value })}
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label htmlFor="total_weight_invoiced">Invoiced Weight (kg) *</Label>
              <Input
                id="total_weight_invoiced"
                type="number"
                step="0.001"
                value={formData.total_weight_invoiced}
                onChange={(e) => setFormData({ ...formData, total_weight_invoiced: e.target.value })}
                placeholder="e.g., 10000"
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="candy_rate">Candy Rate (₹/356kg) *</Label>
              <Input
                id="candy_rate"
                type="number"
                step="0.01"
                value={formData.candy_rate}
                onChange={(e) => setFormData({ ...formData, candy_rate: e.target.value })}
                placeholder="e.g., 65000"
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="bale_count">Bale Count</Label>
              <Input
                id="bale_count"
                type="number"
                value={formData.bale_count}
                onChange={(e) => setFormData({ ...formData, bale_count: e.target.value })}
                placeholder="e.g., 50"
              />
            </div>
          </div>

          {/* File uploads */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Invoice Document</Label>
              <div
                {...invoiceDropzone.getRootProps()}
                className={`
                  border-2 border-dashed rounded-lg p-4 text-center cursor-pointer
                  transition-colors hover:border-primary/50
                  ${invoiceDropzone.isDragActive ? 'border-primary bg-primary/5' : 'border-muted'}
                  ${invoiceFile ? 'border-emerald-500 bg-emerald-50' : ''}
                `}
              >
                <input {...invoiceDropzone.getInputProps()} />
                {invoiceFile ? (
                  <div className="flex items-center justify-center gap-2 text-emerald-700">
                    <FileUp className="h-5 w-5" />
                    <span className="text-sm font-medium">{invoiceFile.name}</span>
                  </div>
                ) : (
                  <div className="text-muted-foreground">
                    <Upload className="h-6 w-6 mx-auto mb-2" />
                    <p className="text-sm">Drop invoice PDF/Image</p>
                  </div>
                )}
              </div>
            </div>

            <div className="space-y-2">
              <Label>Weighbridge Slip</Label>
              <div
                {...weighbridgeDropzone.getRootProps()}
                className={`
                  border-2 border-dashed rounded-lg p-4 text-center cursor-pointer
                  transition-colors hover:border-primary/50
                  ${weighbridgeDropzone.isDragActive ? 'border-primary bg-primary/5' : 'border-muted'}
                  ${weighbridgeFile ? 'border-emerald-500 bg-emerald-50' : ''}
                `}
              >
                <input {...weighbridgeDropzone.getInputProps()} />
                {weighbridgeFile ? (
                  <div className="flex items-center justify-center gap-2 text-emerald-700">
                    <FileUp className="h-5 w-5" />
                    <span className="text-sm font-medium">{weighbridgeFile.name}</span>
                  </div>
                ) : (
                  <div className="text-muted-foreground">
                    <Upload className="h-6 w-6 mx-auto mb-2" />
                    <p className="text-sm">Drop weighbridge slip</p>
                  </div>
                )}
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              {isLoading && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
              Create Inward
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
