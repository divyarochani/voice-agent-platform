import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { useAuthStore } from '@/store/authStore';
import { businessService } from '@/services/business.service';
import { questionnaireService } from '@/services/questionnaire.service';
import type { BusinessProfile } from '@/types/business.types';
import { Card } from '@/components/ui/Card';

export default function SettingsPage() {
  const { user } = useAuthStore();
  const [activeTab, setActiveTab] = useState('profile');
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [logoPreview, setLogoPreview] = useState<string>('');
  const queryClient = useQueryClient();

  // Fetch business profile
  const { data: businessProfile, refetch: refetchBusinessProfile } = useQuery({
    queryKey: ['business-profile'],
    queryFn: async () => {
      try {
        const response = await businessService.get();
        return response.data as BusinessProfile;
      } catch (error) {
        return null;
      }
    },
  });

  // Fetch questionnaire results
  const { data: questionnaireData } = useQuery({
    queryKey: ['user-questionnaire'],
    queryFn: questionnaireService.getUserQuestionnaire,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  const { register, handleSubmit, formState: { errors }, watch, reset } = useForm({
    defaultValues: {
      business_name: '',
      email: '',
      business_type: '',
      business_type_other: '',
      tagline: '',
      description: '',
    }
  });

  // Update form values when businessProfile or user data loads
  useEffect(() => {
    if (businessProfile || user) {
      reset({
        business_name: businessProfile?.business_name || user?.business_name || '',
        email: user?.email || '',
        business_type: user?.business_type || '',
        business_type_other: user?.business_type_other || '',
        tagline: businessProfile?.tagline || '',
        description: businessProfile?.description || '',
      });
    }
  }, [businessProfile, user, reset]);

  // Watch business_type field to show/hide "Other" input
  const businessType = watch('business_type');

  const updateMutation = useMutation({
    mutationFn: async (data: any) => {
      // Upload logo if selected
      if (logoFile) {
        const formData = new FormData();
        formData.append('logo', logoFile);
        const uploadResponse = await businessService.upload(formData);
        data.logo_url = uploadResponse.data.logo_url;
      }
      
      // Update both user and business profile
      await businessService.update(data);
      return data;
    },
    onSuccess: () => {
      toast.success('Profile updated successfully!');
      queryClient.invalidateQueries({ queryKey: ['business-profile'] });
      refetchBusinessProfile();
      setLogoFile(null);
      setLogoPreview('');
    },
    onError: () => {
      toast.error('Failed to update profile');
    }
  });

  const handleLogoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setLogoFile(file);
      const reader = new FileReader();
      reader.onload = (e) => {
        setLogoPreview(e.target?.result as string);
      };
      reader.readAsDataURL(file);
    }
  };

  const tabs = [
    { id: 'profile', name: 'Profile', icon: '👤' },
    { id: 'business-profile', name: 'Business Profile', icon: '📊' },
    { id: 'integrations', name: 'Integrations', icon: '🔗' },
    { id: 'billing', name: 'Billing', icon: '💳' },
    { id: 'notifications', name: 'Notifications', icon: '🔔' },
  ];

  return (
    <ModernLayout>
      <div className="p-8 max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Settings</h1>
          <p className="text-gray-600">
            Manage your account settings and preferences
          </p>
        </div>

        <div className="flex gap-8">
          {/* Sidebar */}
          <div className="w-64 flex-shrink-0">
            <nav className="space-y-1">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`w-full flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-lg transition-colors ${
                    activeTab === tab.id
                      ? 'bg-blue-50 text-blue-700 border border-blue-200'
                      : 'text-gray-700 hover:text-gray-900 hover:bg-gray-50'
                  }`}
                >
                  <span className="text-lg">{tab.icon}</span>
                  {tab.name}
                </button>
              ))}
            </nav>
          </div>

          {/* Content */}
          <div className="flex-1">
            {activeTab === 'profile' && (
              <div className="bg-white border border-gray-200 rounded-xl p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-6">Profile Information</h2>
                <form onSubmit={handleSubmit((data) => updateMutation.mutate(data))} className="space-y-6">
                  
                  {/* Logo Upload */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Business Logo
                    </label>
                    <div className="flex items-center gap-4">
                      <div className="w-16 h-16 border-2 border-dashed border-gray-300 rounded-lg flex items-center justify-center overflow-hidden">
                        {logoPreview ? (
                          <img src={logoPreview} alt="Logo preview" className="w-full h-full object-cover" />
                        ) : businessProfile?.logo_url && !businessProfile.logo_url.includes('placeholder') ? (
                          <img src={businessProfile.logo_url} alt="Current logo" className="w-full h-full object-cover" />
                        ) : (
                          <span className="text-gray-400 text-xs">Logo</span>
                        )}
                      </div>
                      <div>
                        <input
                          type="file"
                          accept="image/*"
                          onChange={handleLogoChange}
                          className="hidden"
                          id="logo-upload"
                        />
                        <label
                          htmlFor="logo-upload"
                          className="cursor-pointer inline-flex items-center px-3 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
                        >
                          Choose Logo
                        </label>
                        <p className="text-xs text-gray-500 mt-1">PNG, JPG up to 2MB</p>
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Business Name
                      </label>
                      <input
                        {...register('business_name', { required: 'Business name is required' })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                      />
                      {errors.business_name && (
                        <p className="text-red-500 text-sm mt-1">{errors.business_name.message}</p>
                      )}
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Email Address
                      </label>
                      <input
                        {...register('email', { required: 'Email is required' })}
                        type="email"
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                      />
                      {errors.email && (
                        <p className="text-red-500 text-sm mt-1">{errors.email.message}</p>
                      )}
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Tagline
                    </label>
                    <input
                      {...register('tagline')}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                      placeholder="A short tagline for your business"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Business Type
                    </label>
                    <select
                      {...register('business_type')}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    >
                      <option value="">Select your industry…</option>
                      <option value="Footwear / Fashion">👟 Footwear / Fashion</option>
                      <option value="Catering / Food">🍽️ Catering / Food</option>
                      <option value="Real Estate">🏠 Real Estate</option>
                      <option value="Education">📚 Education / Coaching</option>
                      <option value="E-commerce">🛍️ E-commerce</option>
                      <option value="Healthcare">🏥 Healthcare</option>
                      <option value="Other">💼 Other</option>
                    </select>
                    
                    {/* Show input field when "Other" is selected */}
                    {businessType === 'Other' && (
                      <div className="mt-3 animate-in fade-in slide-in-from-top-2 duration-200">
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                          Specify Your Business Type
                        </label>
                        <input
                          {...register('business_type_other')}
                          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                          placeholder="e.g. Automobile, Textile, Manufacturing…"
                        />
                      </div>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Description
                    </label>
                    <textarea
                      {...register('description')}
                      rows={3}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                      placeholder="Describe your business..."
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={updateMutation.isPending}
                    className="px-4 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
                  >
                    {updateMutation.isPending ? 'Saving...' : 'Save Profile'}
                  </button>
                </form>
              </div>
            )}

            {activeTab === 'business-profile' && (
              <div className="space-y-6">
                {questionnaireData ? (
                  <>
                    <div className="bg-white border border-gray-200 rounded-xl p-6">
                      <h2 className="text-lg font-semibold text-gray-900 mb-6">Business Analysis Results</h2>
                      
                      {/* Business Analysis Grid */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        <Card className="p-6">
                          <h3 className="text-lg font-semibold text-gray-900 mb-4">Business Overview</h3>
                          <div className="space-y-3">
                            <div>
                              <span className="text-sm font-medium text-gray-500">Industry:</span>
                              <p className="text-gray-900 capitalize">
                                {questionnaireData.industryCategory || 'Not specified'}
                              </p>
                            </div>
                            <div>
                              <span className="text-sm font-medium text-gray-500">Business Size:</span>
                              <p className="text-gray-900 capitalize">
                                {questionnaireData.businessSizeEstimate || 'Not specified'}
                              </p>
                            </div>
                            <div>
                              <span className="text-sm font-medium text-gray-500">Sales Maturity:</span>
                              <p className="text-gray-900 capitalize">
                                {questionnaireData.salesMaturity || 'Not specified'}
                              </p>
                            </div>
                            <div>
                              <span className="text-sm font-medium text-gray-500">Automation Readiness:</span>
                              <p className="text-gray-900 capitalize">
                                {questionnaireData.automationReadiness || 'Not specified'}
                              </p>
                            </div>
                            <div>
                              <span className="text-sm font-medium text-gray-500">Estimated Monthly Leads:</span>
                              <p className="text-gray-900">
                                {questionnaireData.estimatedMonthlyLeads || 'Not specified'}
                              </p>
                            </div>
                          </div>
                        </Card>

                        <Card className="p-6">
                          <h3 className="text-lg font-semibold text-gray-900 mb-4">SWOT Analysis</h3>
                          
                          {/* Strengths */}
                          <div className="mb-4">
                            <h4 className="text-sm font-semibold text-green-700 mb-2 flex items-center gap-2">
                              <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                              Strengths
                            </h4>
                            <div className="space-y-1">
                              {questionnaireData.swotStrengths && questionnaireData.swotStrengths.length > 0 ? (
                                questionnaireData.swotStrengths.slice(0, 2).map((strength, index) => (
                                  <div key={index} className="flex items-start gap-2">
                                    <div className="w-1.5 h-1.5 bg-green-400 rounded-full mt-2 flex-shrink-0"></div>
                                    <span className="text-sm text-gray-700">{strength}</span>
                                  </div>
                                ))
                              ) : (
                                <p className="text-sm text-gray-500 italic">No strengths identified</p>
                              )}
                            </div>
                          </div>

                          {/* Opportunities */}
                          <div>
                            <h4 className="text-sm font-semibold text-blue-700 mb-2 flex items-center gap-2">
                              <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
                              Opportunities
                            </h4>
                            <div className="space-y-1">
                              {questionnaireData.swotOpportunities && questionnaireData.swotOpportunities.length > 0 ? (
                                questionnaireData.swotOpportunities.slice(0, 2).map((opportunity, index) => (
                                  <div key={index} className="flex items-start gap-2">
                                    <div className="w-1.5 h-1.5 bg-blue-400 rounded-full mt-2 flex-shrink-0"></div>
                                    <span className="text-sm text-gray-700">{opportunity}</span>
                                  </div>
                                ))
                              ) : (
                                <p className="text-sm text-gray-500 italic">No opportunities identified</p>
                              )}
                            </div>
                          </div>
                        </Card>

                        <Card className="p-6">
                          <h3 className="text-lg font-semibold text-gray-900 mb-4">Key Challenges</h3>
                          <div className="space-y-2">
                            {questionnaireData.keyChallenges && questionnaireData.keyChallenges.length > 0 ? (
                              questionnaireData.keyChallenges.map((challenge, index) => (
                                <div key={index} className="flex items-center gap-2">
                                  <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                                  <span className="text-gray-900">{challenge}</span>
                                </div>
                              ))
                            ) : (
                              <p className="text-gray-500 italic">No challenges identified</p>
                            )}
                          </div>
                        </Card>

                        <Card className="p-6">
                          <h3 className="text-lg font-semibold text-gray-900 mb-4">Value Propositions</h3>
                          <div className="space-y-2">
                            {questionnaireData.keyValuePropositions && questionnaireData.keyValuePropositions.length > 0 ? (
                              questionnaireData.keyValuePropositions.map((value, index) => (
                                <div key={index} className="flex items-center gap-2">
                                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                                  <span className="text-gray-900">{value}</span>
                                </div>
                              ))
                            ) : (
                              <p className="text-gray-500 italic">No value propositions available</p>
                            )}
                          </div>
                        </Card>
                      </div>

                      {questionnaireData.targetMarketSummary && (
                        <Card className="p-6">
                          <h3 className="text-lg font-semibold text-gray-900 mb-4">Target Market Summary</h3>
                          <p className="text-gray-700">{questionnaireData.targetMarketSummary}</p>
                        </Card>
                      )}

                      {questionnaireData.automationReadiness && (
                        <Card className="p-6 bg-blue-50 border-blue-200">
                          <h3 className="text-lg font-semibold text-gray-900 mb-4">Automation Readiness Assessment</h3>
                          <div className="flex items-center gap-3 mb-3">
                            <div className={`px-3 py-1 rounded-full text-sm font-medium ${
                              questionnaireData.automationReadiness === 'high' ? 'bg-green-100 text-green-800' :
                              questionnaireData.automationReadiness === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                              'bg-red-100 text-red-800'
                            }`}>
                              {questionnaireData.automationReadiness.toUpperCase()} READINESS
                            </div>
                          </div>
                          <p className="text-gray-700">
                            {questionnaireService.getAutomationReadinessDescription(questionnaireData.automationReadiness)}
                          </p>
                        </Card>
                      )}
                    </div>
                  </>
                ) : (
                  <div className="bg-white border border-gray-200 rounded-xl p-6">
                    <div className="text-center py-12">
                      <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
                        <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                      </div>
                      <h3 className="text-lg font-medium text-gray-900 mb-2">No Business Profile Available</h3>
                      <p className="text-gray-600 mb-4">
                        Complete the business questionnaire to see your detailed business analysis and insights.
                      </p>
                      <button
                        onClick={() => window.location.href = '/know-your-business'}
                        className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium text-sm rounded-lg transition-colors"
                      >
                        Complete Questionnaire
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                        </svg>
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeTab === 'integrations' && (
              <div className="bg-white border border-gray-200 rounded-xl p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">Integrations</h2>
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 border border-gray-200 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                        <span className="text-red-600 font-bold">T</span>
                      </div>
                      <div>
                        <h3 className="font-medium text-gray-900">Twilio</h3>
                        <p className="text-sm text-gray-600">Voice calling service</p>
                      </div>
                    </div>
                    <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      Connected
                    </span>
                  </div>

                  <div className="flex items-center justify-between p-4 border border-gray-200 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                        <span className="text-blue-600 font-bold">AI</span>
                      </div>
                      <div>
                        <h3 className="font-medium text-gray-900">Azure OpenAI</h3>
                        <p className="text-sm text-gray-600">GPT-4.1 for script generation</p>
                      </div>
                    </div>
                    <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      Connected
                    </span>
                  </div>

                  <div className="flex items-center justify-between p-4 border border-gray-200 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                        <span className="text-purple-600 font-bold">E</span>
                      </div>
                      <div>
                        <h3 className="font-medium text-gray-900">ElevenLabs</h3>
                        <p className="text-sm text-gray-600">Premium voice synthesis</p>
                      </div>
                    </div>
                    <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      Connected
                    </span>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'billing' && (
              <div className="bg-white border border-gray-200 rounded-xl p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">Billing & Usage</h2>
                <div className="space-y-6">
                  <div className="grid grid-cols-3 gap-4">
                    <div className="text-center p-4 bg-gray-50 rounded-lg">
                      <div className="text-2xl font-bold text-gray-900">Free</div>
                      <div className="text-sm text-gray-600">Current Plan</div>
                    </div>
                    <div className="text-center p-4 bg-gray-50 rounded-lg">
                      <div className="text-2xl font-bold text-gray-900">0</div>
                      <div className="text-sm text-gray-600">Calls This Month</div>
                    </div>
                    <div className="text-center p-4 bg-gray-50 rounded-lg">
                      <div className="text-2xl font-bold text-gray-900">∞</div>
                      <div className="text-sm text-gray-600">Remaining</div>
                    </div>
                  </div>
                  <div className="text-center py-8">
                    <p className="text-gray-600 mb-4">You're on the free plan with unlimited usage during beta.</p>
                    <button className="px-4 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors">
                      Upgrade Plan
                    </button>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'notifications' && (
              <div className="bg-white border border-gray-200 rounded-xl p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">Notification Preferences</h2>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-medium text-gray-900">Call Completions</h3>
                      <p className="text-sm text-gray-600">Get notified when calls finish</p>
                    </div>
                    <input type="checkbox" defaultChecked className="rounded" />
                  </div>
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-medium text-gray-900">Campaign Results</h3>
                      <p className="text-sm text-gray-600">Daily summary of campaign performance</p>
                    </div>
                    <input type="checkbox" defaultChecked className="rounded" />
                  </div>
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-medium text-gray-900">System Updates</h3>
                      <p className="text-sm text-gray-600">New features and maintenance notices</p>
                    </div>
                    <input type="checkbox" className="rounded" />
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </ModernLayout>
  );
}