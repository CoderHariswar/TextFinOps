import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  fetchCottonInwards,
  fetchCottonInward,
  createCottonInward,
  updateCottonInward,
  deleteCottonInward,
  reconcileInward,
  fetchDocumentsForInward,
  uploadDocument,
} from '@/lib/api'
import type { CottonInwardCreate, CottonInwardUpdate, DocumentType } from '@/types'

// List all cotton inwards with polling
export function useCottonInwards(
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  search?: string,
) {
  return useQuery({
    queryKey: ['cotton-inwards', page, pageSize, status, search],
    queryFn: () => fetchCottonInwards(page, pageSize, status, search),
    refetchInterval: 5000, // Poll every 5 seconds
  })
}

// Get single cotton inward
export function useCottonInward(id: number | undefined) {
  return useQuery({
    queryKey: ['cotton-inward', id],
    queryFn: () => fetchCottonInward(id!),
    enabled: !!id,
    refetchInterval: 3000, // Poll faster for detail view
  })
}

// Create cotton inward
export function useCreateCottonInward() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: CottonInwardCreate) => createCottonInward(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cotton-inwards'] })
    },
  })
}

// Update cotton inward
export function useUpdateCottonInward() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: CottonInwardUpdate }) =>
      updateCottonInward(id, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['cotton-inwards'] })
      queryClient.invalidateQueries({ queryKey: ['cotton-inward', variables.id] })
    },
  })
}

// Delete cotton inward
export function useDeleteCottonInward() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (id: number) => deleteCottonInward(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cotton-inwards'] })
    },
  })
}

// Reconcile inward
export function useReconcileInward() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ id, receivedWeight }: { id: number; receivedWeight: number }) =>
      reconcileInward(id, receivedWeight),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['cotton-inwards'] })
      queryClient.invalidateQueries({ queryKey: ['cotton-inward', variables.id] })
    },
  })
}

// Get documents for inward
export function useDocumentsForInward(cottonInwardId: number | undefined) {
  return useQuery({
    queryKey: ['documents', cottonInwardId],
    queryFn: () => fetchDocumentsForInward(cottonInwardId!),
    enabled: !!cottonInwardId,
    refetchInterval: 3000,
  })
}

// Upload document
export function useUploadDocument() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({
      file,
      cottonInwardId,
      documentType,
    }: {
      file: File
      cottonInwardId: number
      documentType: DocumentType
    }) => uploadDocument(file, cottonInwardId, documentType),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['documents', variables.cottonInwardId] })
      queryClient.invalidateQueries({ queryKey: ['cotton-inward', variables.cottonInwardId] })
      queryClient.invalidateQueries({ queryKey: ['cotton-inwards'] })
    },
  })
}
