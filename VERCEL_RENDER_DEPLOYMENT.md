# Deployment Guide: Vercel + Render

This guide walks you through deploying your full-stack application with:
- **Frontend** on Vercel (React/Vite)
- **Backend** on Render (FastAPI + MongoDB + Redis + Celery)

---

## Architecture Overview

```
Frontend (Vercel) → Backend API (Render Web Service)
                  → MongoDB (Render Database)
                  → Redis (Render Database)
                  → Celery Worker (Render Background Worker)
```

---

## Part 1: Deploy Backend to Render

### Step 1: Prepare Backend for Render

Create a `render.yaml` file in your project root:

```yaml
services:
  # FastAPI Backend
  - type: web
    name: kainskep-backend
    env: python
    region: oregon
    buildCommand: "cd backend && pip install -r requirements.txt && playwright install chromium"
    startCommand: "cd backend && uvicorn main:socket_app --host 0.0.0.0 --port $PORT"
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.0
      - key: MONGODB_URL
        fromDatabase:
          name: kainskep-mongodb
          property: connectionString
      - key: REDIS_URL
        fromDatabase:
          name: kainskep-redis
          property: connectionString
      - key: JWT_SECRET
        generateValue: true
      - key: OPENAI_API_KEY
        sync: false
      - key: TWILIO_ACCOUNT_SID
        sync: false
      - key: TWILIO_AUTH_TOKEN
        sync: false
      - key: ELEVENLABS_API_KEY
        sync: false
      - key: DEEPGRAM_API_KEY
        sync: false
      - key: AZURE_SPEECH_KEY
        sync: false
      - key: AZURE_SPEECH_REGION
        sync: false
      - key: AZURE_COMMUNICATION_CONNECTION_STRING
        sync: false

  # Celery Worker
  - type: worker
    name: kainskep-worker
    env: python
    region: oregon
    buildCommand: "cd backend && pip install -r requirements.txt"
    startCommand: "cd backend && celery -A celery_worker worker --loglevel=info"
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.0
      - key: MONGODB_URL
        fromDatabase:
          name: kainskep-mongodb
          property: connectionString
      - key: REDIS_URL
        fromDatabase:
          name: kainskep-redis
          property: connectionString
      - key: OPENAI_API_KEY
        sync: false

databases:
  - name: kainskep-mongodb
    databaseName: kainskep
    user: kainskep

  - name: kainskep-redis
    plan: starter
```

### Step 2: Create Render Account & Deploy

1. Go to [render.com](https://render.com) and sign up
2. Click "New +" → "Blueprint"
3. Connect your GitHub repository
4. Render will detect `render.yaml` and create all services
5. Add environment variables in Render dashboard for each service:
   - OPENAI_API_KEY
   - TWILIO_ACCOUNT_SID
   - TWILIO_AUTH_TOKEN
   - ELEVENLABS_API_KEY
   - DEEPGRAM_API_KEY
   - AZURE_SPEECH_KEY
   - AZURE_SPEECH_REGION
   - AZURE_COMMUNICATION_CONNECTION_STRING

### Step 3: Alternative - Manual Render Setup

If you prefer manual setup:

#### 3a. Create MongoDB Database
1. Dashboard → "New +" → "PostgreSQL" (or use MongoDB Atlas)
2. For MongoDB Atlas:
   - Go to [mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas)
   - Create free cluster
   - Get connection string
   - Add to Render as environment variable

#### 3b. Create Redis Database
1. Dashboard → "New +" → "Redis"
2. Name: `kainskep-redis`
3. Plan: Starter (free)
4. Copy the Internal Redis URL

#### 3c. Create Web Service (Backend)
1. Dashboard → "New +" → "Web Service"
2. Connect repository
3. Settings:
   - Name: `kainskep-backend`
   - Region: Oregon (or closest to you)
   - Branch: `main`
   - Root Directory: `backend`
   - Runtime: Python 3
   - Build Command: `pip install -r requirements.txt && playwright install chromium`
   - Start Command: `uvicorn main:socket_app --host 0.0.0.0 --port $PORT`
4. Add environment variables (see list above)
5. Click "Create Web Service"

#### 3d. Create Background Worker (Celery)
1. Dashboard → "New +" → "Background Worker"
2. Connect same repository
3. Settings:
   - Name: `kainskep-worker`
   - Region: Oregon
   - Branch: `main`
   - Root Directory: `backend`
   - Runtime: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `celery -A celery_worker worker --loglevel=info`
4. Add same environment variables as backend
5. Click "Create Background Worker"

### Step 4: Get Backend URL

Once deployed, your backend URL will be:
```
https://kainskep-backend.onrender.com
```

Copy this URL - you'll need it for frontend deployment.

---

## Part 2: Deploy Frontend to Vercel

### Step 1: Prepare Frontend for Vercel

Create `vercel.json` in the `frontend` directory:

```json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "devCommand": "npm run dev",
  "installCommand": "npm install",
  "framework": "vite",
  "rewrites": [
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ]
}
```

### Step 2: Update Frontend API Configuration

Update `frontend/src/services/api.ts` to use environment variable:

```typescript
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
```

### Step 3: Deploy to Vercel

#### Option A: Vercel CLI (Recommended)

1. Install Vercel CLI:
```bash
npm install -g vercel
```

2. Navigate to frontend directory:
```bash
cd frontend
```

3. Login to Vercel:
```bash
vercel login
```

4. Deploy:
```bash
vercel
```

5. Follow prompts:
   - Set up and deploy? `Y`
   - Which scope? (Select your account)
   - Link to existing project? `N`
   - Project name: `kainskep-frontend`
   - Directory: `./` (already in frontend)
   - Override settings? `N`

6. Set environment variable:
```bash
vercel env add VITE_API_URL
```
Enter your Render backend URL: `https://kainskep-backend.onrender.com`

7. Deploy to production:
```bash
vercel --prod
```

#### Option B: Vercel Dashboard

1. Go to [vercel.com](https://vercel.com) and sign up
2. Click "Add New" → "Project"
3. Import your GitHub repository
4. Configure:
   - Framework Preset: Vite
   - Root Directory: `frontend`
   - Build Command: `npm run build`
   - Output Directory: `dist`
5. Add Environment Variable:
   - Key: `VITE_API_URL`
   - Value: `https://kainskep-backend.onrender.com`
6. Click "Deploy"

### Step 4: Update CORS in Backend

Update `backend/main.py` CORS settings with your Vercel URL:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://your-app.vercel.app",
        "http://localhost:3000",
        "http://localhost:5173"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
```

Redeploy backend on Render after this change.

---

## Part 3: Post-Deployment Configuration

### 1. Update Webhook URLs

Update webhook URLs in your external services:

**Twilio:**
- Voice URL: `https://kainskep-backend.onrender.com/api/twilio/voice`
- Status Callback: `https://kainskep-backend.onrender.com/api/twilio/status`

**WhatsApp (Azure):**
- Webhook URL: `https://kainskep-backend.onrender.com/api/whatsapp/webhook`

### 2. Test Your Deployment

1. Visit your Vercel URL: `https://your-app.vercel.app`
2. Try logging in
3. Check browser console for errors
4. Test API calls

### 3. Monitor Services

**Render:**
- View logs: Dashboard → Service → Logs
- Monitor metrics: Dashboard → Service → Metrics

**Vercel:**
- View deployments: Dashboard → Project → Deployments
- Check analytics: Dashboard → Project → Analytics

---

## Troubleshooting

### Backend Issues

**Problem: Service won't start**
- Check Render logs for errors
- Verify all environment variables are set
- Ensure MongoDB and Redis are running

**Problem: Database connection fails**
- Verify MongoDB connection string
- Check if MongoDB Atlas IP whitelist includes Render IPs (0.0.0.0/0 for all)

**Problem: Celery worker not processing tasks**
- Check worker logs in Render
- Verify Redis connection
- Ensure REDIS_URL is set correctly

### Frontend Issues

**Problem: API calls fail**
- Check VITE_API_URL is set correctly
- Verify CORS settings in backend
- Check browser console for errors

**Problem: Build fails**
- Check build logs in Vercel
- Verify all dependencies in package.json
- Ensure TypeScript has no errors

**Problem: 404 on page refresh**
- Verify `vercel.json` rewrites are configured
- Check Vercel deployment settings

### Performance Issues

**Render Free Tier:**
- Services sleep after 15 minutes of inactivity
- First request after sleep takes 30-60 seconds
- Upgrade to paid plan for always-on services

**Solution: Keep-alive service**
- Use a service like UptimeRobot to ping your backend every 10 minutes
- Or upgrade to Render's paid plan ($7/month)

---

## Cost Breakdown

### Free Tier
- **Vercel**: Free (Hobby plan)
- **Render**: Free (with limitations)
  - Web Service: 750 hours/month
  - Background Worker: 750 hours/month
  - Redis: 25MB storage
  - Services sleep after 15 min inactivity

### Paid Plans (Recommended for Production)
- **Vercel Pro**: $20/month
- **Render**:
  - Web Service: $7/month (always-on)
  - Background Worker: $7/month
  - Redis: $10/month (1GB)
  - **Total**: ~$24/month

### Alternative: MongoDB Atlas
- Free tier: 512MB storage
- Shared cluster: $9/month (2GB)

---

## Environment Variables Checklist

### Backend (Render)
- [ ] MONGODB_URL
- [ ] REDIS_URL
- [ ] JWT_SECRET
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

### Frontend (Vercel)
- [ ] VITE_API_URL

---

## Next Steps

1. Set up custom domain (optional)
2. Configure SSL certificates (automatic on both platforms)
3. Set up monitoring and alerts
4. Configure backup strategy for MongoDB
5. Implement CI/CD pipeline with GitHub Actions

---

## Support Resources

- **Render Docs**: https://render.com/docs
- **Vercel Docs**: https://vercel.com/docs
- **FastAPI Deployment**: https://fastapi.tiangolo.com/deployment/
- **Vite Deployment**: https://vitejs.dev/guide/static-deploy.html

---

## Quick Commands Reference

```bash
# Vercel
vercel                    # Deploy to preview
vercel --prod            # Deploy to production
vercel env ls            # List environment variables
vercel logs              # View logs

# Local Testing
cd backend && uvicorn main:socket_app --reload
cd frontend && npm run dev

# Check Render Services
# Use Render dashboard or CLI: https://render.com/docs/cli
```

---

**Deployment Complete!** 🎉

Your application should now be live:
- Frontend: `https://your-app.vercel.app`
- Backend: `https://kainskep-backend.onrender.com`
