import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(amount)
}

export function formatWeight(kg: number, decimals: number = 2): string {
  return `${kg.toLocaleString('en-IN', { maximumFractionDigits: decimals })} kg`
}

export function formatPercent(value: number): string {
  return `${value.toFixed(2)}%`
}

export function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })
}

export function formatDateTime(dateString: string): string {
  return new Date(dateString).toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function getStatusColor(status: string): string {
  switch (status) {
    case 'matched':
      return 'bg-emerald-500'
    case 'shortage':
      return 'bg-red-500'
    case 'processing':
    case 'pending':
      return 'bg-amber-500'
    case 'error':
      return 'bg-gray-500'
    default:
      return 'bg-gray-400'
  }
}

export function getStatusBgColor(status: string): string {
  switch (status) {
    case 'matched':
      return 'bg-emerald-100 text-emerald-800'
    case 'shortage':
      return 'bg-red-100 text-red-800'
    case 'processing':
    case 'pending':
      return 'bg-amber-100 text-amber-800'
    case 'error':
      return 'bg-gray-100 text-gray-800'
    default:
      return 'bg-gray-100 text-gray-600'
  }
}

// Constants
export const KG_PER_CANDY = 356
export const ALLOWABLE_LOSS_PERCENT = 0.5
