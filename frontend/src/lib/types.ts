/** Tipos compartidos con la API. */

export type UserRole = 'admin' | 'editor' | 'viewer'

export interface User {
  id: number
  email: string
  full_name: string | null
  role: UserRole
  is_active: boolean
  created_at: string
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface AuditLog {
  id: number
  user_id: number | null
  user_email: string | null
  action: string
  entity: string
  detail: string | null
  ip_address: string | null
  created_at: string
}

export interface HealthStatus {
  status: string
  database: string
}
