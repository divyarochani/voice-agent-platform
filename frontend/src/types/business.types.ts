export interface Address { street: string; city: string; state: string; pincode: string; country: string; }
export interface Social   { instagram: string; facebook: string; linkedin: string; }
export interface BusinessProfile {
  _id?: string; user_id?: string;
  owner_name: string; owner_phone: string; owner_email: string; designation: string;
  business_name: string; business_type: string; tagline: string; description: string;
  address: Address; logo_url: string; images: string[];
  website: string; gstin: string; established_year: number; employee_count: string;
  social: Social; verified: boolean; created_at?: string;
}
