import { useState } from 'react'
import { DataTable } from '@/components/dashboard/DataTable'
import { CreateInwardModal } from '@/components/dashboard/CreateInwardModal'
import { useCottonInwards } from '@/hooks/useCottonInward'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Package,
  Plus,
  RefreshCw,
  Search,
  TrendingDown,
} from 'lucide-react'

export default function Dashboard() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false)

  const { data, isLoading, refetch, isFetching } = useCottonInwards(
    page,
    20,
    statusFilter || undefined,
    search || undefined
  )

  // Calculate stats from the data
  const stats = {
    total: data?.total || 0,
    matched: data?.items.filter((i) => i.status === 'matched').length || 0,
    shortage: data?.items.filter((i) => i.status === 'shortage').length || 0,
    processing: data?.items.filter((i) => i.status === 'processing' || i.status === 'pending').length || 0,
  }

  const statCards = [
    {
      title: 'Total Inwards',
      value: stats.total,
      icon: Package,
      color: 'text-blue-600',
      bgColor: 'bg-blue-100',
    },
    {
      title: 'Matched',
      value: stats.matched,
      icon: CheckCircle2,
      color: 'text-emerald-600',
      bgColor: 'bg-emerald-100',
    },
    {
      title: 'Shortage',
      value: stats.shortage,
      icon: TrendingDown,
      color: 'text-red-600',
      bgColor: 'bg-red-100',
    },
    {
      title: 'Processing',
      value: stats.processing,
      icon: Clock,
      color: 'text-amber-600',
      bgColor: 'bg-amber-100',
    },
  ]

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Procurement Dashboard</h1>
          <p className="text-muted-foreground">
            Monitor cotton inward transactions and reconciliation status
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => refetch()}
            disabled={isFetching}
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${isFetching ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
          <Button onClick={() => setIsCreateModalOpen(true)}>
            <Plus className="h-4 w-4 mr-2" />
            New Inward
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((stat) => (
          <Card key={stat.title} className="overflow-hidden">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    {stat.title}
                  </p>
                  <p className="text-3xl font-bold mt-1">{stat.value}</p>
                </div>
                <div className={`p-3 rounded-full ${stat.bgColor}`}>
                  <stat.icon className={`h-6 w-6 ${stat.color}`} />
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Alert for pending debit notes */}
      {stats.shortage > 0 && (
        <div className="flex items-center gap-4 p-4 rounded-lg border-l-4 border-l-red-500 bg-red-50 dark:bg-red-950/30">
          <AlertTriangle className="h-5 w-5 text-red-600" />
          <div>
            <p className="font-medium text-red-800 dark:text-red-200">
              {stats.shortage} transactions require debit notes
            </p>
            <p className="text-sm text-red-600 dark:text-red-300">
              Review and generate debit notes for shortage cases exceeding 0.5% allowable loss
            </p>
          </div>
        </div>
      )}

      {/* Data Table Card */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Cotton Inward Records</CardTitle>
              <CardDescription>
                Real-time status of all cotton procurement transactions
              </CardDescription>
            </div>
            <div className="flex items-center gap-3">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search by ginner, invoice, truck..."
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value)
                    setPage(1) // Reset to first page on search
                  }}
                  className="pl-9 w-[300px]"
                />
              </div>
              <select
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value)
                  setPage(1)
                }}
                className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2"
              >
                <option value="">All Status</option>
                <option value="pending">Pending</option>
                <option value="processing">Processing</option>
                <option value="matched">Matched</option>
                <option value="shortage">Shortage</option>
                <option value="error">Error</option>
              </select>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <DataTable
            data={data?.items || []}
            isLoading={isLoading}
            page={page}
            totalPages={data?.total_pages || 1}
            onPageChange={setPage}
          />
        </CardContent>
      </Card>

      {/* Create Modal */}
      <CreateInwardModal
        open={isCreateModalOpen}
        onOpenChange={setIsCreateModalOpen}
      />
    </div>
  )
}
