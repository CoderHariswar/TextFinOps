import type {
  CottonInward,
  CottonInwardCreate,
  CottonInwardListResponse,
  CottonInwardUpdate,
  Document,
  DocumentListResponse,
  DocumentType,
  DocumentUploadResponse,
  ReconciliationResult,
} from '@/types'

const API_BASE = import.meta.env.VITE_API_URL || ''
const API_V1 = `${API_BASE}/api/v1`

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorBody = await response.text()
    throw new ApiError(response.status, errorBody || response.statusText)
  }
  
  if (response.status === 204) {
    return null as T
  }
  
  return response.json()
}

// Cotton Inward API
export async function fetchCottonInwards(
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  search?: string,
): Promise<CottonInwardListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  })
  
  if (status) params.append('status_filter', status)
  if (search) params.append('search', search)
  
  const response = await fetch(`${API_V1}/cotton-inwards?${params}`)
  return handleResponse<CottonInwardListResponse>(response)
}

export async function fetchCottonInward(id: number): Promise<CottonInward> {
  const response = await fetch(`${API_V1}/cotton-inwards/${id}`)
  return handleResponse<CottonInward>(response)
}

export async function createCottonInward(data: CottonInwardCreate): Promise<CottonInward> {
  const response = await fetch(`${API_V1}/cotton-inwards`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<CottonInward>(response)
}

export async function updateCottonInward(
  id: number,
  data: CottonInwardUpdate,
): Promise<CottonInward> {
  const response = await fetch(`${API_V1}/cotton-inwards/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handleResponse<CottonInward>(response)
}

export async function deleteCottonInward(id: number): Promise<void> {
  const response = await fetch(`${API_V1}/cotton-inwards/${id}`, {
    method: 'DELETE',
  })
  return handleResponse<void>(response)
}

export async function reconcileInward(
  id: number,
  receivedWeight: number,
): Promise<ReconciliationResult> {
  const response = await fetch(`${API_V1}/cotton-inwards/${id}/reconcile`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ total_weight_received: receivedWeight }),
  })
  return handleResponse<ReconciliationResult>(response)
}

// Documents API
export async function uploadDocument(
  file: File,
  cottonInwardId: number,
  documentType: DocumentType,
): Promise<DocumentUploadResponse> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('cotton_inward_id', String(cottonInwardId))
  formData.append('document_type', documentType)
  
  const response = await fetch(`${API_V1}/documents/upload`, {
    method: 'POST',
    body: formData,
  })
  return handleResponse<DocumentUploadResponse>(response)
}

export async function fetchDocumentsForInward(
  cottonInwardId: number,
): Promise<DocumentListResponse> {
  const response = await fetch(`${API_V1}/documents/inward/${cottonInwardId}`)
  return handleResponse<DocumentListResponse>(response)
}

export async function fetchDocument(id: number): Promise<Document> {
  const response = await fetch(`${API_V1}/documents/${id}`)
  return handleResponse<Document>(response)
}

export async function deleteDocument(id: number): Promise<void> {
  const response = await fetch(`${API_V1}/documents/${id}`, {
    method: 'DELETE',
  })
  return handleResponse<void>(response)
}

// Health check
export async function checkHealth(): Promise<{ status: string }> {
  const response = await fetch(`${API_BASE}/health`)
  return handleResponse<{ status: string }>(response)
}
