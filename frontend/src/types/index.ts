// Type definitions for TexFinOps frontend

export type InwardStatus = 'pending' | 'processing' | 'matched' | 'shortage' | 'error'

export interface CottonInward {
  id: number
  ginner_name: string
  invoice_no: string
  truck_no: string
  invoice_date: string
  total_weight_invoiced: number
  total_weight_received: number | null
  candy_rate: number
  bale_count: number | null
  micronaire_value: number | null
  shortage_kg: number | null
  shortage_percent: number | null
  allowable_loss_kg: number | null
  debit_qty_kg: number | null
  debit_amount: number | null
  status: InwardStatus
  remarks: string | null
  created_at: string
  updated_at: string
  is_debit_required: boolean
  rate_per_kg: number | null
}

export interface CottonInwardListResponse {
  items: CottonInward[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface CottonInwardCreate {
  ginner_name: string
  invoice_no: string
  truck_no: string
  invoice_date: string
  total_weight_invoiced: number
  candy_rate: number
  bale_count?: number
  micronaire_value?: number
  remarks?: string
}

export interface CottonInwardUpdate {
  ginner_name?: string
  invoice_no?: string
  truck_no?: string
  invoice_date?: string
  total_weight_invoiced?: number
  total_weight_received?: number
  candy_rate?: number
  bale_count?: number
  micronaire_value?: number
  remarks?: string
  status?: InwardStatus
}

export interface ReconciliationResult {
  shortage_kg: number
  shortage_percent: number
  allowable_loss_kg: number
  debit_qty_kg: number
  debit_amount: number
  status: InwardStatus
  is_debit_required: boolean
}

export type DocumentType = 'invoice' | 'weighbridge'

export interface Document {
  id: number
  cotton_inward_id: number
  document_type: DocumentType
  original_filename: string
  mime_type: string
  file_size_bytes: number | null
  is_processed: boolean
  ocr_confidence: number | null
  ocr_parsed_json: Record<string, unknown> | null
  processing_error: string | null
  created_at: string
  processed_at: string | null
}

export interface DocumentUploadResponse {
  id: number
  document_type: DocumentType
  original_filename: string
  message: string
  task_id: string | null
}

export interface DocumentListResponse {
  items: Document[]
  total: number
}
