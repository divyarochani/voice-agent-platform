import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { useAuthStore } from '@/store/authStore';
import { useOnboardingStore } from '@/store/onboardingStore';
import { businessService } from '@/services/business.service';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { businessInfoSchema, locationSchema, ownerSchema } from '@/utils/validators';
import { INDIAN_STATES, EMPLOYEE_COUNTS } from '@/utils/constants';
import { useDropzone } from 'react-dropzone';

const STEPS = [
  { num:1, title:'Business Info',    sub:'About your business',    icon:'🏢' },
  { num:2, title:'Location',         sub:'Where you operate',      icon:'📍' },
  { num:3, title:'Owner Details',    sub:'Point of contact',       icon:'👤' },
  { num:4, title:'Brand Media',      sub:'Logo & photos',          icon:'🖼️' },
];

function StepSidebar({ current }: { current: number }) {
  return (
    <aside className="w-[280px] flex-shrink-0">
      <div className="flex items-center gap-2.5 mb-8">
        <div className="w-8 h-8 rounded-[10px] bg-gradient-to-br from-primary to-violet-DEFAULT flex items-center justify-center text-white text-sm">🎙</div>
        <span className="text-[15px] font-extrabold text-text">Kainskep Agent <span className="text-primary">AI</span></span>
      </div>
      <div className="text-[11px] font-bold uppercase tracking-[.08em] text-text-3 mb-4">Setup your profile</div>
      <div className="flex flex-col gap-0">
        {STEPS.map((s,i) => {
          const done = current > s.num; const active = current === s.num;
          return (
            <div key={s.num} className="flex gap-3 pb-5 relative last:pb-0">
              {i < STEPS.length-1 && <div className="absolute left-[13px] top-7 bottom-0 w-[1.5px] bg-border"/>}
              <div className={`w-7 h-7 rounded-full flex items-center justify-center text-[11px] font-black flex-shrink-0 z-10 border-2 transition-all ${
                done   ? 'bg-success border-success text-white'
                : active ? 'bg-primary border-primary text-white'
                         : 'bg-white border-border text-text-3'}`}>
                {done ? '✓' : s.num}
              </div>
              <div className="pt-0.5">
                <div className={`text-[13px] font-bold ${active?'text-text':done?'text-success':'text-text-3'}`}>{s.title}</div>
                <div className="text-[11px] text-text-3 mt-0.5">{s.sub}</div>
              </div>
            </div>
          );
        })}
      </div>
    </aside>
  );
}

export default function OnboardingPage() {
  const { user, setUser } = useAuthStore();
  const { step, setStep, data, setData } = useOnboardingStore();
  const [logo, setLogo] = useState<File|null>(null);
  const [images, setImages] = useState<File[]>([]);
  const [logoPreview, setLogoPreview] = useState('');
  const [imgPreviews, setImgPreviews] = useState<string[]>([]);
  const nav = useNavigate();

  const bizForm  = useForm({ resolver: zodResolver(businessInfoSchema) });
  const locForm  = useForm({ resolver: zodResolver(locationSchema) });
  const ownForm  = useForm({ resolver: zodResolver(ownerSchema) });

  const logoDz = useDropzone({ accept:{'image/*':[]}, maxFiles:1, onDrop: files => {
    setLogo(files[0]); setLogoPreview(URL.createObjectURL(files[0]));
  }});
  const imgsDz = useDropzone({ accept:{'image/*':[]}, maxFiles:5, onDrop: files => {
    setImages(prev => [...prev, ...files].slice(0,5));
    setImgPreviews(prev => [...prev, ...files.map(f=>URL.createObjectURL(f))].slice(0,5));
  }});

  const lookupPincode = async (pin: string) => {
    if (pin.length!==6) return;
    try {
      const res = await fetch(`https://api.postalpincode.in/pincode/${pin}`);
      const json = await res.json();
      if (json[0].Status==='Success') {
        const po = json[0].PostOffice[0];
        locForm.setValue('city', po.District);
        locForm.setValue('state', po.State);
      }
    } catch {}
  };

  const saveMutation = useMutation({
    mutationFn: async (payload: any) => {
      const fd = new FormData();
      if (logo)   fd.append('logo', logo);
      images.forEach(img => fd.append('images', img));
      const uploadRes = logo||images.length ? await businessService.upload(fd) : { data: { logo_url:'', images:[] } };
      return businessService.save({ ...payload, logo_url: uploadRes.data.logo_url, images: uploadRes.data.images });
    },
    onSuccess: () => {
      toast.success('Profile saved!');
      if (user) setUser({ ...user, onboarding_complete: true });
      nav('/dashboard');
    },
    onError: () => toast.error('Could not save profile. Try again.'),
  });

  const nextStep = async () => {
    if (step===1) {
      const ok = await bizForm.trigger(); if (!ok) return;
      setData(bizForm.getValues()); setStep(2);
    } else if (step===2) {
      const ok = await locForm.trigger(); if (!ok) return;
      setData({ address: locForm.getValues() as any }); setStep(3);
    } else if (step===3) {
      const ok = await ownForm.trigger(); if (!ok) return;
      setData(ownForm.getValues()); setStep(4);
    } else {
      saveMutation.mutate({ ...data, business_name: user?.business_name, business_type: user?.business_type });
    }
  };

  return (
    <div className="min-h-screen bg-bg flex">
      <div className="w-[320px] flex-shrink-0 bg-white border-r border-border p-8 flex flex-col">
        <StepSidebar current={step}/>
        <div className="mt-auto pt-8">
          <div className="text-[12px] text-text-3 leading-relaxed">Complete your business profile to personalize your AI calling scripts and enable local lead scraping.</div>
        </div>
      </div>

      <div className="flex-1 flex flex-col">
        <div className="flex-1 overflow-y-auto px-10 py-10 max-w-[680px]">
          {/* Step 1 */}
          {step===1 && (
            <div className="animate-fade-up">
              <div className="eyebrow bg-primary-light text-primary border border-primary-mid mb-3">Step 1 of 4</div>
              <h1 className="text-[28px] font-extrabold text-text tracking-[-0.5px] mb-2">Tell us about your business</h1>
              <p className="text-[14px] text-text-2 mb-7">This helps AI personalize your calling scripts with the right context.</p>
              <div className="space-y-4">
                <Input label="Business Name" value={user?.business_name||''} readOnly prefix="🏢" hint="From your signup — edit in settings"/>
                <Input label="Tagline" placeholder="e.g. Best catering in Delhi NCR" prefix="✍️" {...bizForm.register('tagline')} error={bizForm.formState.errors.tagline?.message}/>
                <div>
                  <label className="block text-[12px] font-semibold text-text-2 mb-1.5">Description</label>
                  <textarea className="input-base h-[86px] resize-none" placeholder="Brief description of your business (max 300 chars)" {...bizForm.register('description')}/>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <Input label="Year Established" type="number" placeholder="2018" prefix="📅" {...bizForm.register('established_year',{valueAsNumber:true})} error={bizForm.formState.errors.established_year?.message}/>
                  <div>
                    <label className="block text-[12px] font-semibold text-text-2 mb-1.5">Team Size</label>
                    <select className="input-base" {...bizForm.register('employee_count')}>
                      <option value="">Select…</option>
                      {EMPLOYEE_COUNTS.map(e=><option key={e}>{e}</option>)}
                    </select>
                  </div>
                </div>
                <Input label="Website" placeholder="https://yourbusiness.com" prefix="🌐" {...bizForm.register('website')} error={bizForm.formState.errors.website?.message}/>
              </div>
            </div>
          )}

          {/* Step 2 */}
          {step===2 && (
            <div className="animate-fade-up">
              <div className="eyebrow bg-teal-light text-teal border border-cyan-200 mb-3">Step 2 of 4</div>
              <h1 className="text-[28px] font-extrabold text-text tracking-[-0.5px] mb-2">Where is your business located?</h1>
              <p className="text-[14px] text-text-2 mb-7">Used for local lead scraping and calling compliance.</p>
              <div className="space-y-4">
                <Input label="Street Address" placeholder="Plot 12, Sector 18, Rohini" prefix="📍" {...locForm.register('street')} error={locForm.formState.errors.street?.message}/>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[12px] font-semibold text-text-2 mb-1.5">Pincode</label>
                    <input className="input-base" placeholder="110085" maxLength={6}
                      {...locForm.register('pincode')}
                      onChange={e => { locForm.setValue('pincode',e.target.value); lookupPincode(e.target.value); }}/>
                    {locForm.formState.errors.pincode && <p className="text-danger text-[11px] mt-1 font-medium">{locForm.formState.errors.pincode.message}</p>}
                    <p className="text-text-3 text-[11px] mt-1">Auto-fills city & state</p>
                  </div>
                  <Input label="City" placeholder="New Delhi" prefix="🏙️" {...locForm.register('city')} error={locForm.formState.errors.city?.message}/>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[12px] font-semibold text-text-2 mb-1.5">State</label>
                    <select className="input-base" {...locForm.register('state')}>
                      <option value="">Select state…</option>
                      {INDIAN_STATES.map(s=><option key={s}>{s}</option>)}
                    </select>
                    {locForm.formState.errors.state && <p className="text-danger text-[11px] mt-1 font-medium">{locForm.formState.errors.state.message}</p>}
                  </div>
                  <Input label="Country" defaultValue="India" readOnly prefix="🌍" {...locForm.register('country')}/>
                </div>
              </div>
            </div>
          )}

          {/* Step 3 */}
          {step===3 && (
            <div className="animate-fade-up">
              <div className="eyebrow bg-violet-light text-violet border border-violet-200 mb-3">Step 3 of 4</div>
              <h1 className="text-[28px] font-extrabold text-text tracking-[-0.5px] mb-2">Who is the point of contact?</h1>
              <p className="text-[14px] text-text-2 mb-7">We may contact you regarding your account or support.</p>
              <div className="space-y-4">
                <Input label="Owner Full Name" placeholder="Rajesh Kumar Sharma" prefix="👤" {...ownForm.register('owner_name')} error={ownForm.formState.errors.owner_name?.message}/>
                <div>
                  <label className="block text-[12px] font-semibold text-text-2 mb-1.5">Owner Phone</label>
                  <div className="flex gap-2">
                    <div className="input-base w-16 flex-shrink-0 text-text-3 text-center cursor-default">+91</div>
                    <input className="input-base flex-1" placeholder="9876543210" maxLength={10} {...ownForm.register('owner_phone')}/>
                  </div>
                  {ownForm.formState.errors.owner_phone && <p className="text-danger text-[11px] mt-1 font-medium">{ownForm.formState.errors.owner_phone.message}</p>}
                </div>
                <Input label="Owner Email" defaultValue={user?.email||''} readOnly prefix="✉️"/>
                <Input label="Designation / Role" placeholder="Founder, CEO, Manager…" prefix="💼" {...ownForm.register('designation')}/>
                <Input label="GSTIN (optional)" placeholder="22AAAAA0000A1Z5" prefix="🧾" {...ownForm.register('gstin')} hint="15-character GST Identification Number" error={ownForm.formState.errors.gstin?.message}/>
              </div>
            </div>
          )}

          {/* Step 4 */}
          {step===4 && (
            <div className="animate-fade-up">
              <div className="eyebrow bg-success-light text-success border border-emerald-200 mb-3">Step 4 of 4</div>
              <h1 className="text-[28px] font-extrabold text-text tracking-[-0.5px] mb-2">Add your brand visuals</h1>
              <p className="text-[14px] text-text-2 mb-7">Your logo and photos help personalize your platform experience.</p>
              <div className="space-y-6">
                {/* Logo */}
                <div>
                  <label className="block text-[12px] font-semibold text-text-2 mb-2">Business Logo</label>
                  <div className="flex items-start gap-4">
                    <div {...logoDz.getRootProps()} className="w-[100px] h-[100px] rounded-full border-2 border-dashed border-border-2 flex items-center justify-center cursor-pointer hover:border-primary transition-colors overflow-hidden flex-shrink-0">
                      <input {...logoDz.getInputProps()}/>
                      {logoPreview ? <img src={logoPreview} className="w-full h-full object-cover"/> : <span className="text-2xl">📷</span>}
                    </div>
                    <div className="pt-2">
                      <div className="text-[13px] font-semibold text-text mb-1">Upload your logo</div>
                      <div className="text-[12px] text-text-3 mb-2">JPG, PNG, WebP — max 2MB</div>
                      <div className="text-[12px] text-text-3">Will be displayed as a circle crop</div>
                    </div>
                  </div>
                </div>
                {/* Images */}
                <div>
                  <label className="block text-[12px] font-semibold text-text-2 mb-2">Business Images <span className="text-text-3 font-normal">(up to 5)</span></label>
                  <div {...imgsDz.getRootProps()} className="border-2 border-dashed border-border-2 rounded-xl p-6 text-center cursor-pointer hover:border-primary hover:bg-primary-light/50 transition-all">
                    <input {...imgsDz.getInputProps()}/>
                    {imgPreviews.length===0 ? (
                      <div>
                        <div className="text-3xl mb-2">📂</div>
                        <div className="text-[13px] font-semibold text-text mb-1">Drop images here or click to browse</div>
                        <div className="text-[12px] text-text-3">JPG, PNG, WebP — max 5MB each</div>
                      </div>
                    ) : (
                      <div className="grid grid-cols-3 gap-2 text-left" onClick={e=>e.stopPropagation()}>
                        {imgPreviews.map((src,i)=>(
                          <div key={i} className="relative group">
                            <img src={src} className="w-full h-24 object-cover rounded-lg"/>
                            <button onClick={()=>{ setImages(p=>p.filter((_,j)=>j!==i)); setImgPreviews(p=>p.filter((_,j)=>j!==i)); }}
                              className="absolute top-1 right-1 w-5 h-5 rounded-full bg-danger text-white text-[10px] opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">✕</button>
                          </div>
                        ))}
                        {imgPreviews.length<5 && <div className="h-24 rounded-lg border-2 border-dashed border-border-2 flex items-center justify-center text-text-3 text-xl cursor-pointer hover:border-primary">+</div>}
                      </div>
                    )}
                  </div>
                </div>
                {/* Socials */}
                <div>
                  <label className="block text-[12px] font-semibold text-text-2 mb-2">Social Links <span className="text-text-3 font-normal">(optional)</span></label>
                  <div className="space-y-2.5">
                    <Input placeholder="@yourbusiness" prefix="📸" hint="Instagram handle"/>
                    <Input placeholder="facebook.com/yourbusiness" prefix="👍" hint="Facebook page URL"/>
                    <Input placeholder="linkedin.com/company/yourbusiness" prefix="💼" hint="LinkedIn company page"/>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Bottom bar */}
        <div className="border-t border-border bg-white px-10 py-4 flex items-center justify-between">
          <button onClick={()=>nav('/dashboard')} className="text-[13px] text-text-3 hover:text-text-2 transition-colors font-medium">Skip for now →</button>
          <div className="flex items-center gap-3">
            {step>1 && <Button variant="ghost" onClick={()=>setStep(step-1)}>← Back</Button>}
            <Button onClick={nextStep} loading={saveMutation.isPending} size="md">
              {step===4 ? 'Save & Go to Dashboard →' : 'Save & Continue →'}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
