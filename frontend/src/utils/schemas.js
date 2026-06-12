/**
 * Zod validation schemas for all forms.
 */
import { z } from 'zod'

export const loginSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
})

export const createUserSchema = z.object({
  name: z.string().min(2, 'Name must be at least 2 characters'),
  email: z.string().email('Invalid email address'),
  role: z.enum(['IT_ADMIN', 'HOD', 'IT_HELP', 'END_USER']),
  department: z.string().min(1, 'Department is required'),
  hod: z.number().optional().nullable(),
})

export const approveRejectSchema = z.object({
  notes: z.string().max(500, 'Notes cannot exceed 500 characters').optional(),
})

export const softwareRequestSchema = z.object({
  software_ids: z.array(z.number()).min(1, 'Please select at least one software item'),
})
