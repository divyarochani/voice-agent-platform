import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'react-hot-toast';
import { useAuthStore } from '@/store/authStore';
import SignupPage      from '@/pages/SignupPage';
import LoginPage       from '@/pages/LoginPage';
import OnboardingPage  from '@/pages/OnboardingPage';
import DashboardPage   from '@/pages/DashboardPage';
import NewAgentStep1   from '@/pages/NewAgentStep1';
import NewAgentStep2   from '@/pages/NewAgentStep2';
import NewAgentStep3   from '@/pages/NewAgentStep3';
import LiveCallsPage   from '@/pages/LiveCallsPage';
import ResultsPage     from '@/pages/ResultsPage';
import AllLiveCallsPage from '@/pages/AllLiveCallsPage';
import AllResultsPage  from '@/pages/AllResultsPage';
import SettingsPage    from '@/pages/SettingsPage';
import AgentLeadsPage  from '@/pages/AgentLeadsPage';
import EmailCampaignsPage from '@/pages/EmailCampaignsPage';
import { KnowYourBusinessPage } from '@/pages/KnowYourBusinessPage';
import { TestAnalysisDisplay } from '@/pages/TestAnalysisDisplay';

const qc = new QueryClient({ defaultOptions:{ queries:{ staleTime:30000, retry:1 } } });

function PrivateRoute({ children }: { children: JSX.Element }) {
  const { isAuthenticated } = useAuthStore();
  return isAuthenticated ? children : <Navigate to="/login" replace/>;
}

function OnboardingGuard({ children }: { children: JSX.Element }) {
  const { isAuthenticated, user } = useAuthStore();
  if (!isAuthenticated) return <Navigate to="/login" replace/>;
  if (!user?.onboarding_complete) return <Navigate to="/onboarding" replace/>;
  return children;
}

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Routes>
          <Route path="/"          element={<Navigate to="/dashboard" replace/>}/>
          <Route path="/signup"    element={<SignupPage/>}/>
          <Route path="/login"     element={<LoginPage/>}/>
          <Route path="/onboarding" element={<PrivateRoute><OnboardingPage/></PrivateRoute>}/>
          <Route path="/know-your-business" element={<OnboardingGuard><KnowYourBusinessPage/></OnboardingGuard>}/>
          <Route path="/test-analysis" element={<TestAnalysisDisplay/>}/>
          <Route path="/dashboard" element={<OnboardingGuard><DashboardPage/></OnboardingGuard>}/>
          <Route path="/agents/new/step1" element={<OnboardingGuard><NewAgentStep1/></OnboardingGuard>}/>
          <Route path="/agents/new/step2" element={<OnboardingGuard><NewAgentStep2/></OnboardingGuard>}/>
          <Route path="/agents/new/step3" element={<OnboardingGuard><NewAgentStep3/></OnboardingGuard>}/>
          <Route path="/live-calls" element={<OnboardingGuard><AllLiveCallsPage/></OnboardingGuard>}/>
          <Route path="/results" element={<OnboardingGuard><AllResultsPage/></OnboardingGuard>}/>
          <Route path="/settings" element={<OnboardingGuard><SettingsPage/></OnboardingGuard>}/>
          <Route path="/agents/:id/live"    element={<OnboardingGuard><LiveCallsPage/></OnboardingGuard>}/>
          <Route path="/agents/:id/results" element={<OnboardingGuard><ResultsPage/></OnboardingGuard>}/>
          <Route path="/agents/:agentId/leads" element={<OnboardingGuard><AgentLeadsPage/></OnboardingGuard>}/>
          <Route path="/agents/:agentId/email-campaigns" element={<OnboardingGuard><EmailCampaignsPage/></OnboardingGuard>}/>
          <Route path="*" element={<Navigate to="/dashboard" replace/>}/>
        </Routes>
      </BrowserRouter>
      <Toaster position="bottom-right" toastOptions={{ style:{ fontFamily:'Plus Jakarta Sans,sans-serif', fontSize:'13px', fontWeight:600, borderRadius:'12px', boxShadow:'0 12px 40px rgba(15,22,35,.12)' } }}/>
    </QueryClientProvider>
  );
}
