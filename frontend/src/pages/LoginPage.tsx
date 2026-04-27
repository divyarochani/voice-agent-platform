import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useNavigate } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { loginSchema, type LoginForm } from '@/utils/validators';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/store/authStore';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';

export default function LoginPage() {
  const nav = useNavigate(); 
  const { setAuth } = useAuthStore();
  const { register, handleSubmit, formState:{errors} } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });
  
  const mutation = useMutation({
    mutationFn: authService.login,
    onSuccess: (res) => {
      console.log('SUCCESS: Login worked');
      setAuth(res.data.user, res.data.token);
      nav(res.data.user.onboarding_complete ? '/dashboard' : '/onboarding');
    },
    onError: (error: any) => {
      console.log('ERROR: Login failed');
      console.log('Login error:', error);
      const errorMessage = error?.response?.data?.detail || error?.response?.data?.message || 'Invalid email or password';
      toast.error(errorMessage);
    },
  });

  return (
    <div className="min-h-screen flex items-center justify-center px-4 bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="w-full max-w-md">
        <div className="bg-white rounded-2xl shadow-2xl p-8 border border-gray-100">
          {/* Header */}
          <div className="text-center mb-8">
            <div className="w-14 h-14 bg-gradient-to-br from-blue-600 to-purple-600 rounded-xl flex items-center justify-center text-2xl mx-auto mb-4 shadow-lg">
              🎙
            </div>
            <h1 className="text-2xl font-bold text-gray-900 mb-2">
              Sign in to Kainskep Agent AI
            </h1>
            <p className="text-gray-600 text-sm">
              Access your AI calling agents and campaigns
            </p>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit((data) => {
            console.log('FORM SUBMIT: Starting login with', data);
            mutation.mutate(data);
          })} className="space-y-6">
            <Input 
              label="Email" 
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
              placeholder="Your password" 
              error={errors.password?.message} 
              {...register('password')}
            />
            <Button 
              type="submit" 
              fullWidth 
              size="lg" 
              loading={mutation.isPending}
            >
              Sign In →
            </Button>
          </form>

          <p className="text-center mt-6 text-sm text-gray-600">
            No account?{' '}
            <Link to="/signup" className="text-blue-600 font-semibold hover:underline">
              Create one free
            </Link>
          </p>

          {/* Pills */}
          <div className="grid grid-cols-3 gap-3 mt-6 pt-6 border-t border-gray-100">
            <div className="text-center p-3 bg-gray-50 rounded-lg">
              <div className="text-lg font-bold text-blue-600">Free</div>
              <div className="text-xs text-gray-500">Setup cost</div>
            </div>
            <div className="text-center p-3 bg-gray-50 rounded-lg">
              <div className="text-lg font-bold text-blue-600">2 min</div>
              <div className="text-xs text-gray-500">To first call</div>
            </div>
            <div className="text-center p-3 bg-gray-50 rounded-lg">
              <div className="text-lg font-bold text-blue-600">Auto</div>
              <div className="text-xs text-gray-500">Agent creation</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
