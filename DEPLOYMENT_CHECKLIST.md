# Deployment Checklist

Use this checklist to ensure smooth deployment to Vercel and Render.

## Pre-Deployment

### 1. Code Preparation
- [ ] All code committed to Git
- [ ] No sensitive data in code (API keys, passwords)
- [ ] `.env` files in `.gitignore`
- [ ] Dependencies up to date in `requirements.txt` and `package.json`

### 2. Environment Variables Ready
- [ ] MongoDB connection string (from MongoDB Atlas or Render)
- [ ] Redis connection string (from Render)
- [ ] All API keys collected:
  - [ ] OpenAI API Key
  - [ ] Twilio Account SID & Auth Token
  - [ ] Twilio Phone Number
  - [ ] ElevenLabs API Key
  - [ ] Deepgram API Key
  - [ ] Azure Speech Key & Region
  - [ ] Azure Communication Connection String
  - [ ] Cloudinary credentials

### 3. External Services Setup
- [ ] MongoDB Atlas cluster created (or using Render PostgreSQL)
- [ ] Twilio account configured
- [ ] Azure Communication Services configured
- [ ] Cloudinary account set up

---

## Backend Deployment (Render)

### Step 1: Create Render Account
- [ ] Sign up at [render.com](https://render.com)
- [ ] Connect GitHub account
- [ ] Verify email

### Step 2: Create Redis Database
- [ ] Dashboard → New + → Redis
- [ ] Name: `kainskep-redis`
- [ ] Plan: Starter (Free)
- [ ] Copy Internal Redis URL

### Step 3: Create Web Service (Backend API)
- [ ] Dashboard → New + → Web Service
- [ ] Connect repository
- [ ] Configure:
  - Name: `kainskep-backend`
  - Region: Oregon (or closest)
  - Branch: `main`
  - Root Directory: `backend`
  - Runtime: Python 3
  - Build Command: `pip install -r requirements.txt && playwright install chromium`
  - Start Command: `uvicorn main:socket_app --host 0.0.0.0 --port $PORT`

### Step 4: Add Environment Variables to Web Service
- [ ] MONGODB_URL
- [ ] REDIS_URL (from Step 2)
- [ ] JWT_SECRET (generate random string)
- [ ] OPENAI_API_KEY
- [ ] TWILIO_ACCOUNT_SID
- [ ] TWILIO_AUTH_TOKEN
- [ ] TWILIO_PHONE_NUMBER
- [ ] ELEVENLABS_API_KEY
- [ ] DEEPGRAM_API_KEY
- [ ] AZURE_SPEECH_KEY
- [ ] AZURE_SPEECH_REGION
- [ ] AZURE_COMMUNICATION_CONNECTION_STRING
- [ ] AZURE_COMMUNICATION_SENDER_ADDRESS
- [ ] CLOUDINARY_CLOUD_NAME
- [ ] CLOUDINARY_API_KEY
- [ ] CLOUDINARY_API_SECRET

### Step 5: Create Background Worker (Celery)
- [ ] Dashboard → New + → Background Worker
- [ ] Connect same repository
- [ ] Configure:
  - Name: `kainskep-worker`
  - Region: Oregon
  - Branch: `main`
  - Root Directory: `backend`
  - Runtime: Python 3
  - Build Command: `pip install -r requirements.txt`
  - Start Command: `celery -A celery_worker worker --loglevel=info`
- [ ] Add same environment variables as Web Service

### Step 6: Verify Backend Deployment
- [ ] Web Service shows "Live" status
- [ ] Worker shows "Live" status
- [ ] Visit `https://your-backend.onrender.com/health`
- [ ] Should return: `{"status": "ok", "service": "Kainskep Agent AI"}`
- [ ] Copy backend URL for frontend deployment

---

## Frontend Deployment (Vercel)

### Step 1: Install Vercel CLI (Optional)
```bash
npm install -g vercel
```

### Step 2: Deploy via Vercel Dashboard
- [ ] Go to [vercel.com](https://vercel.com)
- [ ] Sign up / Login
- [ ] Click "Add New" → "Project"
- [ ] Import GitHub repository
- [ ] Configure:
  - Framework Preset: Vite
  - Root Directory: `frontend`
  - Build Command: `npm run build`
  - Output Directory: `dist`
  - Install Command: `npm install`

### Step 3: Add Environment Variables
- [ ] Add `VITE_API_URL` = `https://your-backend.onrender.com`
- [ ] Add `VITE_WS_URL` = `https://your-backend.onrender.com`

### Step 4: Deploy
- [ ] Click "Deploy"
- [ ] Wait for build to complete
- [ ] Copy Vercel URL: `https://your-app.vercel.app`

### Step 5: Verify Frontend Deployment
- [ ] Visit your Vercel URL
- [ ] Check browser console for errors
- [ ] Try logging in
- [ ] Test API connectivity

---

## Post-Deployment Configuration

### 1. Update Backend CORS
- [ ] Edit `backend/main.py`
- [ ] Add Vercel URL to `allow_origins`:
```python
allow_origins=[
    "https://your-app.vercel.app",
    "http://localhost:3000",
    "http://localhost:5173"
]
```
- [ ] Commit and push changes
- [ ] Render will auto-redeploy

### 2. Update Webhook URLs

#### Twilio Console
- [ ] Go to Twilio Console → Phone Numbers
- [ ] Select your phone number
- [ ] Update Voice & Messaging:
  - Voice URL: `https://your-backend.onrender.com/api/twilio/voice`
  - Status Callback: `https://your-backend.onrender.com/api/twilio/status`
  - Messaging URL: `https://your-backend.onrender.com/api/sms/webhook`

#### Azure Communication Services
- [ ] Update WhatsApp webhook:
  - URL: `https://your-backend.onrender.com/api/whatsapp/webhook`

### 3. Test End-to-End
- [ ] Create test account on frontend
- [ ] Create test agent
- [ ] Upload test leads
- [ ] Initiate test call
- [ ] Verify call completes
- [ ] Check transcripts appear
- [ ] Test WhatsApp messaging
- [ ] Test SMS functionality

---

## Monitoring & Maintenance

### Render Monitoring
- [ ] Set up email alerts in Render dashboard
- [ ] Monitor service logs regularly
- [ ] Check Redis memory usage
- [ ] Monitor MongoDB storage

### Vercel Monitoring
- [ ] Check deployment logs
- [ ] Monitor build times
- [ ] Review analytics dashboard

### Performance Optimization
- [ ] Set up UptimeRobot to prevent Render sleep (free tier)
  - Ping URL: `https://your-backend.onrender.com/health`
  - Interval: Every 10 minutes
- [ ] Consider upgrading to paid plans for production:
  - Render Web Service: $7/month (always-on)
  - Render Worker: $7/month
  - Render Redis: $10/month

---

## Troubleshooting

### Backend Issues
- [ ] Check Render logs: Dashboard → Service → Logs
- [ ] Verify environment variables are set
- [ ] Test MongoDB connection
- [ ] Test Redis connection
- [ ] Check Celery worker logs

### Frontend Issues
- [ ] Check Vercel deployment logs
- [ ] Verify VITE_API_URL is correct
- [ ] Check browser console for errors
- [ ] Test API endpoint directly
- [ ] Verify CORS settings

### Database Issues
- [ ] MongoDB Atlas: Check IP whitelist (add 0.0.0.0/0)
- [ ] Verify connection string format
- [ ] Check database user permissions
- [ ] Monitor storage limits

---

## Rollback Plan

### If Deployment Fails

#### Render
- [ ] Dashboard → Service → Settings → Redeploy previous version
- [ ] Or: Revert Git commit and push

#### Vercel
- [ ] Dashboard → Project → Deployments
- [ ] Find previous working deployment
- [ ] Click "..." → "Promote to Production"

---

## Success Criteria

- [ ] Frontend loads without errors
- [ ] User can sign up and log in
- [ ] Dashboard displays correctly
- [ ] Can create agents
- [ ] Can upload leads
- [ ] Can initiate calls
- [ ] Calls complete successfully
- [ ] Transcripts appear in real-time
- [ ] WhatsApp messages send
- [ ] SMS messages send
- [ ] All webhooks working

---

## Next Steps After Deployment

1. **Custom Domain** (Optional)
   - [ ] Add custom domain in Vercel
   - [ ] Configure DNS records
   - [ ] Update CORS in backend

2. **SSL Certificates**
   - [ ] Automatic on Vercel
   - [ ] Automatic on Render
   - [ ] Verify HTTPS works

3. **Backup Strategy**
   - [ ] Set up MongoDB Atlas automated backups
   - [ ] Export critical data regularly
   - [ ] Document restore procedures

4. **CI/CD Pipeline** (Optional)
   - [ ] Set up GitHub Actions
   - [ ] Automate testing
   - [ ] Automate deployments

5. **Monitoring & Alerts**
   - [ ] Set up error tracking (Sentry)
   - [ ] Configure uptime monitoring
   - [ ] Set up performance monitoring

---

## Support & Resources

- **Render Support**: https://render.com/docs
- **Vercel Support**: https://vercel.com/docs
- **MongoDB Atlas**: https://docs.atlas.mongodb.com
- **Twilio Docs**: https://www.twilio.com/docs

---

**Deployment Date**: _______________
**Deployed By**: _______________
**Backend URL**: _______________
**Frontend URL**: _______________
