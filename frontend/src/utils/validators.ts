import { z } from 'zod';
export const signupSchema = z.object({
  business_name: z.string().min(2, 'Business name required'),
  business_type: z.string().min(1, 'Select a business type'),
  business_type_other: z.string().optional(),
  email:    z.string().email('Valid email required'),
  password: z.string().min(8, 'Password min 8 characters'),
});
export const loginSchema = z.object({
  email: z.string().email(), password: z.string().min(1),
});
export const businessInfoSchema = z.object({
  tagline:          z.string().max(80).optional(),
  description:      z.string().max(300).optional(),
  established_year: z.number().min(1900).max(new Date().getFullYear()).optional(),
  employee_count:   z.string().optional(),
  website:          z.string().url().optional().or(z.literal('')),
});
export const locationSchema = z.object({
  street:  z.string().min(3, 'Street address required'),
  city:    z.string().min(2, 'City required'),
  state:   z.string().min(2, 'State required'),
  pincode: z.string().regex(/^\d{6}$/, '6-digit pincode required'),
  country: z.string().default('India'),
});
export const ownerSchema = z.object({
  owner_name:  z.string().min(2, 'Name required'),
  owner_phone: z.string().regex(/^\d{10}$/, '10-digit phone required'),
  designation: z.string().optional(),
  gstin:       z.string().regex(/^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$/).optional().or(z.literal('')),
});
export const campaignSchema = z.object({
  campaign_name: z.string().min(2, 'Campaign name required'),
  goal_text:     z.string().min(10, 'Please describe your goal in more detail'),
  language:      z.string(),
  tone:          z.string(),
});
export type SignupForm       = z.infer<typeof signupSchema>;
export type LoginForm        = z.infer<typeof loginSchema>;
export type BusinessInfoForm = z.infer<typeof businessInfoSchema>;
export type LocationForm     = z.infer<typeof locationSchema>;
export type OwnerForm        = z.infer<typeof ownerSchema>;
export type CampaignForm     = z.infer<typeof campaignSchema>;
