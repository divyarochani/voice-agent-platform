# Quick Deploy Guide - TL;DR

Fast track deployment guide for experienced developers.

## 🚀 5-Minute Deploy

### 1. Backend on Render (2 min)

```bash
# Push code to GitHub first
git add .
git commit -m "Prepare for deployment"
git push origin main
```

1. Go to [render.com](https://render.com) → New + → Blueprint
2. Connect repo → Render auto-detects `render.yaml`
3. Add environment variables in dashboard
4. Deploy ✅

**Backend URL**: `https://your-backend.onrender.com`

### 2. Frontend on Vercel (3 min)

```bash
# Install Vercel CLI
npm install -g vercel

# Deploy from frontend directory
cd frontend
vercel login
vercel

# Add environment variable
vercel env add VITE_API_URL
# Enter: https://your-backend.onrender.com

# Deploy to production
vercel --prod
```

**Frontend URL**: `https://your-app.vercel.app`

### 3. Update CORS (1 min)

Edit `backend/main.py`:
```python
allow_origins=["https://your-app.vercel.app", "http://localhost:3000"]
```

Push changes → Render auto-redeploys.

---

## 📋 Required Environment Variables

### Backend (Render)
```
MONGODB_URL=mongodb+srv://...
REDIS_URL=redis://...
JWT_SECRET=your-secret-key
OPENAI_API_KEY=sk-...
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE_NUMBER=+1...
ELEVENLABS_API_KEY=...
DEEPGRAM_API_KEY=...
AZURE_SPEECH_KEY=...
AZURE_SPEECH_REGION=...
AZURE_COMMUNICATION_CONNECTION_STRING=...
```

### Frontend (Vercel)
```
VITE_API_URL=https://your-backend.onrender.com
VITE_WS_URL=https://your-backend.onrender.com
```

---

## 🔧 Manual Setup (Alternative)

### Render - Manual Steps

**1. Create Redis**
- New + → Redis → Name: `kainskep-redis` → Create

**2. Create Web Service**
- New + → Web Service → Connect repo
- Root: `backend`
- Build: `pip install -r requirements.txt && playwright install chromium`
- Start: `uvicorn main:socket_app --host 0.0.0.0 --port $PORT`
- Add env vars → Create

**3. Create Worker**
- New + → Background Worker → Connect repo
- Root: `backend`
- Build: `pip install -r requirements.txt`
- Start: `celery -A celery_worker worker --loglevel=info`
- Add env vars → Create

### Vercel - Dashboard Method

1. [vercel.com](https://vercel.com) → Add New → Project
2. Import repo → Root: `frontend`
3. Framework: Vite
4. Add env var: `VITE_API_URL`
5. Deploy

---

## ✅ Verify Deployment

```bash
# Test backend
curl https://your-backend.onrender.com/health
# Should return: {"status":"ok","service":"Kainskep Agent AI"}

# Test frontend
# Visit: https://your-app.vercel.app
# Try logging in
```

---

## 🐛 Quick Troubleshooting

**Backend won't start?**
- Check Render logs
- Verify all env vars set
- Check MongoDB connection string

**Frontend can't reach backend?**
- Verify VITE_API_URL is correct
- Check CORS settings in backend
- Look at browser console

**Render service sleeping?**
- Free tier sleeps after 15 min
- Use UptimeRobot to ping every 10 min
- Or upgrade to $7/month paid plan

---

## 💰 Cost

**Free Tier**: $0/month
- Vercel: Free
- Render: Free (with sleep)

**Production**: ~$44/month
- Vercel Pro: $20/month
- Render Web: $7/month
- Render Worker: $7/month
- Render Redis: $10/month

---

## 📚 Full Documentation

See `VERCEL_RENDER_DEPLOYMENT.md` for complete guide.
See `DEPLOYMENT_CHECKLIST.md` for step-by-step checklist.

---

## 🆘 Need Help?

1. Check logs in Render/Vercel dashboard
2. Review full deployment guide
3. Check service status pages
4. Contact support

**Happy Deploying!** 🎉
