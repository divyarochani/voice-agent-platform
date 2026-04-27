export const INDIAN_STATES = [
  'Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh',
  'Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand','Karnataka',
  'Kerala','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram',
  'Nagaland','Odisha','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana',
  'Tripura','Uttar Pradesh','Uttarakhand','West Bengal',
  'Delhi','Jammu & Kashmir','Ladakh','Puducherry','Chandigarh',
];
export const BUSINESS_TYPES = [
  { value: 'Footwear / Fashion', label: '👟 Footwear / Fashion' },
  { value: 'Catering / Food',    label: '🍽️ Catering / Food' },
  { value: 'Real Estate',        label: '🏠 Real Estate' },
  { value: 'Education',          label: '📚 Education / Coaching' },
  { value: 'E-commerce',         label: '🛍️ E-commerce' },
  { value: 'Healthcare',         label: '🏥 Healthcare' },
  { value: 'Other',              label: '💼 Other' },
];
export const LANGUAGES = ['🇮🇳 Hinglish', 'हिंदी Hindi', 'English', 'ਪੰਜਾਬੀ Punjabi'];
export const TONES     = ['😊 Friendly', '💼 Professional', '🔥 Urgent'];

// Language mapping for backend API calls
export const LANGUAGE_MAP: Record<string, string> = {
  '🇮🇳 Hinglish': 'Hinglish',
  'हिंदी Hindi': 'Hindi', 
  'English': 'English',
  'ਪੰਜਾਬੀ Punjabi': 'Punjabi'
};

// Tone mapping for backend API calls  
export const TONE_MAP: Record<string, string> = {
  '😊 Friendly': 'Friendly',
  '💼 Professional': 'Professional', 
  '🔥 Urgent': 'Urgent'
};

// Helper functions to clean display values for API
export const cleanLanguage = (displayLang: string): string => {
  return LANGUAGE_MAP[displayLang] || displayLang.replace(/[^\w\s]/g, '').trim();
};

export const cleanTone = (displayTone: string): string => {
  return TONE_MAP[displayTone] || displayTone.replace(/[^\w\s]/g, '').trim();
};
export const SOURCES   = ['Google Maps', 'JustDial'];
export const EMPLOYEE_COUNTS = ['1–10', '11–50', '51–200', '200+'];
export const API_BASE  = import.meta.env.VITE_API_URL || 'http://localhost:8000';
export const WS_BASE   = import.meta.env.VITE_WS_URL  || 'http://localhost:8000';  // Socket.IO uses HTTP, not WS
