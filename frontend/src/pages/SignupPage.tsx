import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useNavigate } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { signupSchema, type SignupForm } from '@/utils/validators';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/store/authStore';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useState } from 'react';

export default function SignupPage() {
  const nav = useNavigate();
  const { setAuth } = useAuthStore();
  const { register, handleSubmit, formState: { errors }, watch } = useForm<SignupForm>({ 
    resolver: zodResolver(signupSchema) 
  });
  
  // Watch business_type field to show/hide "Other" input
  const businessType = watch('business_type');

  const mutation = useMutation({
    mutationFn: authService.signup,
    onSuccess: (res) => {
      setAuth(res.data.user, res.data.token);
      nav('/onboarding');
      toast.success('🎉 Account created! Welcome to Kainskep Agent AI');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to create account');
    },
  });

  return (
    <div className="min-h-screen flex items-center justify-center px-4" 
         style={{
           background: 'linear-gradient(135deg, #f7f8fc 0%, #eff4ff 50%, #f5f3ff 100%)',
           position: 'relative',
           overflow: 'hidden'
         }}>
      {/* Background decorations */}
      <div className="absolute inset-0" 
           style={{
             background: `radial-gradient(ellipse 60% 50% at 20% 30%, rgba(37,99,235,0.06) 0%, transparent 60%),
                         radial-gradient(ellipse 50% 40% at 80% 70%, rgba(124,58,237,0.05) 0%, transparent 60%)`
           }} />
      
      <div className="w-full max-w-[420px] relative z-10">
        <div className="bg-white border-[1.5px] border-[#e4e8f0] rounded-[20px] p-9 shadow-[0_24px_64px_rgba(15,22,35,0.12),0_8px_24px_rgba(15,22,35,0.08)]">
          {/* Header */}
          <div className="text-center mb-7">
            <div className="w-[52px] h-[52px] rounded-[14px] bg-gradient-to-br from-[#2563eb] to-[#7c3aed] flex items-center justify-center text-2xl mx-auto mb-[14px] shadow-[0_8px_24px_rgba(37,99,235,0.25)]">
              🎙
            </div>
            <h1 className="text-[22px] font-extrabold text-[#0f1623] mb-[5px] tracking-[-0.3px]">
              Welcome to Kainskep Agent AI
            </h1>
            <p className="text-[13px] text-[#8896ad]">
              Create your account and launch your first AI calling agent in minutes
            </p>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit(d => mutation.mutate(d))} className="space-y-4">
            <Input 
              label="Business Name" 
              prefix="🏢" 
              placeholder="e.g. Modern Footwear, Sharma Coaching…" 
              error={errors.business_name?.message} 
              {...register('business_name')}
            />
            
            <div className="w-full">
              <label className="block text-[12px] font-semibold text-[#4a5568] mb-1.5">
                Business Type
              </label>
              <div className="relative">
                <span className="absolute left-[13px] top-1/2 -translate-y-1/2 text-[#8896ad] text-sm pointer-events-none">
                  💼
                </span>
                <select 
                  className="w-full px-[14px] py-[10px] pl-[38px] rounded-[12px] bg-white border-[1.5px] border-[#e4e8f0] text-[#0f1623] text-[13px] outline-none transition-all duration-200 font-sans focus:border-[#2563eb] focus:ring-2 focus:ring-[#2563eb]/10 appearance-none"
                  style={{
                    backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%238896ad' stroke-width='2'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E")`,
                    backgroundRepeat: 'no-repeat',
                    backgroundPosition: 'right 12px center',
                    paddingRight: '36px'
                  }}
                  {...register('business_type')}
                >
                  <option value="">Select your industry…</option>
                  <option value="Footwear / Fashion">👟 Footwear / Fashion</option>
                  <option value="Catering / Food">🍽️ Catering / Food</option>
                  <option value="Real Estate">🏠 Real Estate</option>
                  <option value="Education">📚 Education / Coaching</option>
                  <option value="E-commerce">🛍️ E-commerce</option>
                  <option value="Healthcare">🏥 Healthcare</option>
                  <option value="Other">🔧 Other</option>
                </select>
              </div>
              {errors.business_type && (
                <p className="text-[#dc2626] text-[11px] mt-1 font-medium">
                  {errors.business_type.message}
                </p>
              )}
              
              {/* Show input field when "Other" is selected */}
              {businessType === 'Other' && (
                <div className="mt-3 animate-in fade-in slide-in-from-top-2 duration-200">
                  <Input 
                    label="Specify Your Business Type" 
                    prefix="✏️" 
                    placeholder="e.g. Automobile, Textile, Manufacturing…" 
                    {...register('business_type_other')}
                  />
                </div>
              )}
            </div>

            <Input 
              label="Work Email" 
              type="email" 
              prefix="✉️" 
              placeholder="you@company.com" 
              error={errors.email?.message} 
              {...register('email')}
            />
            
            <Input 
              label="Password" 
              type="password" 
              prefix="🔒" 
              placeholder="Create a strong password" 
              error={errors.password?.message} 
              {...register('password')}
            />
            
            <Button 
              type="submit" 
              fullWidth 
              size="lg" 
              loading={mutation.isPending} 
              className="mt-6"
            >
              Create Free Account →
            </Button>
          </form>

          <p className="text-center mt-4 text-[13px] text-[#8896ad]">
            Already have an account?{' '}
            <Link to="/login" className="text-[#2563eb] font-semibold hover:underline">
              Sign in
            </Link>
          </p>

          {/* Pills */}
          <div className="flex gap-[10px] mt-4">
            <div className="flex-1 bg-[#f0f2f8] border-[1.5px] border-[#e4e8f0] rounded-[10px] p-3 text-center">
              <div className="text-[16px] font-extrabold text-[#2563eb] mb-[2px]">Free</div>
              <div className="text-[11px] text-[#8896ad]">Setup cost</div>
            </div>
            <div className="flex-1 bg-[#f0f2f8] border-[1.5px] border-[#e4e8f0] rounded-[10px] p-3 text-center">
              <div className="text-[16px] font-extrabold text-[#2563eb] mb-[2px]">2 min</div>
              <div className="text-[11px] text-[#8896ad]">To first call</div>
            </div>
            <div className="flex-1 bg-[#f0f2f8] border-[1.5px] border-[#e4e8f0] rounded-[10px] p-3 text-center">
              <div className="text-[16px] font-extrabold text-[#2563eb] mb-[2px]">Auto</div>
              <div className="text-[11px] text-[#8896ad]">Agent creation</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
