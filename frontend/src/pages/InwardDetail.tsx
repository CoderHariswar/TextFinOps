import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useCottonInward, useDocumentsForInward } from '@/hooks/useCottonInward'
import { PdfViewer } from '@/components/review/PdfViewer'
import { InwardForm } from '@/components/review/InwardForm'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Loader2, ArrowLeft, FileText, FileImage, Upload } from 'lucide-react'
import type { Document } from '@/types'

export default function InwardDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const inwardId = id ? parseInt(id) : undefined

  const { data: inward, isLoading: inwardLoading } = useCottonInward(inwardId)
  const { data: documents } = useDocumentsForInward(inwardId)

  const [selectedDoc, setSelectedDoc] = useState<Document | null>(null)

  // Select first document by default when loaded
  if (documents?.items.length && !selectedDoc) {
    setSelectedDoc(documents.items[0])
  }

  if (inwardLoading || !inward) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  const invoiceDocs = documents?.items.filter((d) => d.document_type === 'invoice') || []
  const weighbridgeDocs = documents?.items.filter((d) => d.document_type === 'weighbridge') || []

  return (
    <div className="h-[calc(100vh-12rem)]">
      {/* Page Header */}
      <div className="flex items-center gap-4 mb-4">
        <Button variant="ghost" size="sm" onClick={() => navigate('/')}>
          <ArrowLeft className="h-4 w-4 mr-1" />
          Back
        </Button>
        <div>
          <h1 className="text-xl font-semibold">Inward #{inward.id}</h1>
          <p className="text-sm text-muted-foreground">
            {inward.ginner_name} • {inward.invoice_no}
          </p>
        </div>
      </div>

      {/* Split View */}
      <div className="grid grid-cols-2 gap-4 h-full">
        {/* Left Pane - Document Viewer */}
        <Card className="overflow-hidden flex flex-col">
          {/* Document Tabs */}
          <div className="flex border-b bg-muted/30 p-2 gap-2 flex-wrap">
            {invoiceDocs.length === 0 && weighbridgeDocs.length === 0 ? (
              <div className="flex items-center gap-2 text-muted-foreground text-sm p-2">
                <Upload className="h-4 w-4" />
                No documents uploaded yet
              </div>
            ) : (
              <>
                {invoiceDocs.map((doc) => (
                  <Button
                    key={doc.id}
                    variant={selectedDoc?.id === doc.id ? 'secondary' : 'ghost'}
                    size="sm"
                    onClick={() => setSelectedDoc(doc)}
                    className="gap-2"
                  >
                    <FileText className="h-4 w-4" />
                    Invoice
                    {doc.is_processed && (
                      <span className="w-2 h-2 rounded-full bg-emerald-500" />
                    )}
                  </Button>
                ))}
                {weighbridgeDocs.map((doc) => (
                  <Button
                    key={doc.id}
                    variant={selectedDoc?.id === doc.id ? 'secondary' : 'ghost'}
                    size="sm"
                    onClick={() => setSelectedDoc(doc)}
                    className="gap-2"
                  >
                    <FileImage className="h-4 w-4" />
                    Weighbridge
                    {doc.is_processed && (
                      <span className="w-2 h-2 rounded-full bg-emerald-500" />
                    )}
                  </Button>
                ))}
              </>
            )}
          </div>

          {/* Document Content */}
          <div className="flex-1 min-h-0">
            {selectedDoc ? (
              <PdfViewer
                fileUrl={`/api/v1/documents/${selectedDoc.id}/download`}
                originalFilename={selectedDoc.original_filename}
              />
            ) : (
              <div className="flex items-center justify-center h-full text-muted-foreground">
                <div className="text-center">
                  <FileText className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>Select a document to view</p>
                </div>
              </div>
            )}
          </div>

          {/* OCR Info */}
          {selectedDoc?.is_processed && selectedDoc.ocr_confidence && (
            <div className="border-t p-2 bg-muted/30 text-xs text-muted-foreground">
              OCR Confidence: {(selectedDoc.ocr_confidence * 100).toFixed(1)}%
            </div>
          )}
        </Card>

        {/* Right Pane - Editable Form */}
        <Card className="overflow-hidden">
          <InwardForm inward={inward} />
        </Card>
      </div>
    </div>
  )
}
