export interface User {
  _id: string; email: string; business_name: string;
  business_type: string; business_type_other?: string; plan: 'free'|'pro'|'enterprise';
  onboarding_complete: boolean; created_at: string;
}
export interface AuthState {
  user: User | null; token: string | null;
  isAuthenticated: boolean; isLoading: boolean;
}
export interface SignupPayload { email: string; password: string; business_name: string; business_type: string; business_type_other?: string; }
export interface LoginPayload  { email: string; password: string; }
