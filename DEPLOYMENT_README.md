# 🚀 Deployment Guide - Kainskep Agent AI

Complete deployment guide for your Voice Calling Platform.

## 🎯 Quick Start (Recommended)

### Deploy to Azure App Service (Easiest!)

```powershell
# Just run this command:
.\deploy-app-service.ps1

# Wait 20-30 minutes
# Done! ✅
```

**Cost:** ~$54/month (development) | ~$178/month (production)

---

## 📚 Available Deployment Options

### 1. Azure App Service (⭐ Recommended)
- **Easiest deployment** - No Docker needed
- **Lowest cost** - $54/month for dev
- **Fastest setup** - 20-30 minutes
- **Best for:** Beginners, MVPs, Small-Medium apps

📖 **Guide:** [AZURE_APP_SERVICE_DEPLOYMENT.md](AZURE_APP_SERVICE_DEPLOYMENT.md)

```powershell
.\deploy-app-service.ps1
```

---

### 2. Azure Container Apps
- **More flexible** - Docker-based
- **Better scaling** - Auto scale-to-zero
- **Modern architecture** - Kubernetes-based
- **Best for:** Microservices, Large scale apps

📖 **Guide:** [AZURE_DEPLOYMENT_GUIDE.md](AZURE_DEPLOYMENT_GUIDE.md)

```powershell
.\deploy-azure.ps1
```

---

### 3. Other Platforms
- **Vercel + Railway** - $20-70/month
- **DigitalOcean** - $42-54/month
- **AWS** - $115-210/month
- **Render** - $33-63/month

📖 **Guide:** [DEPLOYMENT_OPTIONS.md](DEPLOYMENT_OPTIONS.md)

---

## 🤔 Which One to Choose?

### Quick Decision Tree:

```
Do you know Docker?
├─ No  → Use Azure App Service ✅
└─ Yes → Do you need microservices?
         ├─ No  → Use Azure App Service ✅
         └─ Yes → Use Azure Container Apps
```

### Detailed Comparison:

📖 **See:** [AZURE_DEPLOYMENT_COMPARISON.md](AZURE_DEPLOYMENT_COMPARISON.md)

---

## 📋 Prerequisites

### For Azure App Service:
- ✅ Azure Account (free trial available)
- ✅ Azure CLI installed
- ✅ Git installed
- ✅ Python 3.11+
- ✅ Node.js 18+

### For Azure Container Apps:
- ✅ All of the above, plus:
- ✅ Docker Desktop installed

---

## 💰 Cost Comparison

| Platform | Development | Production |
|----------|-------------|------------|
| **Azure App Service** | $54/month | $178/month |
| **Azure Container Apps** | $76/month | $160/month |
| **Vercel + Railway** | $20/month | $70/month |
| **DigitalOcean** | $42/month | $54/month |
| **AWS** | $115/month | $210/month |

---

## 🚀 Deployment Steps

### Option 1: Automated (Recommended)

#### Azure App Service:
```powershell
# 1. Open PowerShell in project directory
cd C:\path\to\your\project

# 2. Run deployment script
.\deploy-app-service.ps1

# 3. Follow prompts and enter credentials:
#    - OpenAI API Key
#    - Twilio credentials
#    - Azure Communication Services connection string

# 4. Wait 20-30 minutes

# 5. Done! You'll get your URLs
```

#### Azure Container Apps:
```powershell
# 1. Open PowerShell in project directory
cd C:\path\to\your\project

# 2. Run deployment script
.\deploy-azure.ps1

# 3. Follow prompts and enter credentials

# 4. Wait 30-45 minutes

# 5. Done! You'll get your URLs
```

---

### Option 2: Manual Deployment

Follow the detailed guides:
- [Azure App Service Guide](AZURE_APP_SERVICE_DEPLOYMENT.md)
- [Azure Container Apps Guide](AZURE_DEPLOYMENT_GUIDE.md)

---

## 🔑 Required Credentials

Before deployment, gather these:

### 1. OpenAI
- API Key from: https://platform.openai.com/api-keys

### 2. Twilio
- Account SID
- Auth Token
- Phone Number
- Get from: https://console.twilio.com

### 3. Azure Communication Services
- Connection String
- Get from: https://portal.azure.com

### 4. MongoDB (Auto-created)
- Cosmos DB will be created automatically

### 5. Redis (Auto-created)
- Redis Cache will be created automatically

---

## 📊 What Gets Deployed?

### Backend:
- FastAPI application with Socket.IO
- Celery worker for background tasks
- MongoDB (Cosmos DB) for data
- Redis for caching and queues

### Frontend:
- React application (Static Web App)
- Optimized build with Vite
- Connected to backend API

### Services:
- Voice calling (Twilio)
- WhatsApp messaging (Azure Communication Services)
- Speech-to-Text (Azure Speech / Deepgram)
- Text-to-Speech (ElevenLabs / Azure)
- AI processing (OpenAI GPT)

---

## ✅ Post-Deployment Checklist

After deployment completes:

### 1. Test Your Application
```
✅ Visit frontend URL
✅ Create an account
✅ Complete onboarding
✅ Create an agent
✅ Upload test leads
✅ Make a test call
✅ Check live calls page
✅ Verify WebSocket connection
```

### 2. Configure Custom Domain (Optional)
```powershell
# Backend
az webapp config hostname add --webapp-name <app-name> --hostname api.yourdomain.com

# Frontend
az staticwebapp hostname set --name <app-name> --hostname www.yourdomain.com
```

### 3. Set Up Monitoring
```powershell
# Enable Application Insights
az monitor app-insights component create --app kainskep-insights --location eastus --resource-group kainskep-rg
```

### 4. Configure Backups
```powershell
# Enable automatic backups
az webapp config backup create --resource-group kainskep-rg --webapp-name <app-name>
```

### 5. Set Up Alerts
- CPU usage > 80%
- Memory usage > 80%
- Response time > 5s
- Error rate > 5%

---

## 🔍 Monitoring & Logs

### View Backend Logs:
```powershell
az webapp log tail --name <backend-app-name> --resource-group kainskep-rg
```

### View Worker Logs:
```powershell
az webapp log tail --name <backend-app-name>-worker --resource-group kainskep-rg
```

### View Metrics:
```powershell
# Open Azure Portal
https://portal.azure.com

# Navigate to your App Service
# Click "Metrics" in left menu
```

---

## 🐛 Troubleshooting

### Backend not starting?
```powershell
# Check logs
az webapp log tail --name <app-name> --resource-group kainskep-rg

# Restart app
az webapp restart --name <app-name> --resource-group kainskep-rg
```

### WebSocket not working?
```powershell
# Ensure WebSockets are enabled
az webapp config set --name <app-name> --resource-group kainskep-rg --web-sockets-enabled true
```

### Frontend not loading?
```powershell
# Check Static Web App status
az staticwebapp show --name <app-name> --resource-group kainskep-rg

# Redeploy
cd frontend
swa deploy ./dist --deployment-token <token>
```

### Database connection issues?
```powershell
# Verify Cosmos DB is running
az cosmosdb show --name <cosmos-name> --resource-group kainskep-rg

# Check connection string
az cosmosdb keys list --name <cosmos-name> --resource-group kainskep-rg --type connection-strings
```

---

## 🔄 Updating Your Application

### Update Backend:
```powershell
cd backend
git add .
git commit -m "Update backend"
git push azure main
```

### Update Frontend:
```powershell
cd frontend
npm run build
swa deploy ./dist --deployment-token <token>
```

### Update Environment Variables:
```powershell
az webapp config appsettings set --name <app-name> --resource-group kainskep-rg --settings KEY=VALUE
```

---

## 📈 Scaling Your Application

### Scale Up (Increase Resources):
```powershell
# Change to higher tier
az appservice plan update --name kainskep-plan --resource-group kainskep-rg --sku P1V2
```

### Scale Out (More Instances):
```powershell
# Increase instance count
az appservice plan update --name kainskep-plan --resource-group kainskep-rg --number-of-workers 3
```

### Enable Auto-Scaling:
```powershell
az monitor autoscale create \
  --resource-group kainskep-rg \
  --resource kainskep-plan \
  --resource-type Microsoft.Web/serverfarms \
  --name autoscale-plan \
  --min-count 1 \
  --max-count 5 \
  --count 2
```

---

## 💾 Backup & Recovery

### Manual Backup:
```powershell
# Backup Cosmos DB
az cosmosdb sql database backup --account-name <cosmos-name> --resource-group kainskep-rg

# Export data
mongodump --uri="<connection-string>"
```

### Restore:
```powershell
# Restore from backup
mongorestore --uri="<connection-string>" --dir=./backup
```

---

## 🔒 Security Best Practices

### 1. Enable HTTPS Only:
```powershell
az webapp update --name <app-name> --resource-group kainskep-rg --https-only true
```

### 2. Configure CORS:
```powershell
az webapp cors add --name <app-name> --resource-group kainskep-rg --allowed-origins "https://yourdomain.com"
```

### 3. Use Managed Identity:
```powershell
az webapp identity assign --name <app-name> --resource-group kainskep-rg
```

### 4. Store Secrets in Key Vault:
```powershell
az keyvault create --name kainskep-vault --resource-group kainskep-rg --location eastus
```

---

## 📞 Support & Resources

### Documentation:
- [Azure App Service Docs](https://docs.microsoft.com/azure/app-service/)
- [Azure Container Apps Docs](https://docs.microsoft.com/azure/container-apps/)
- [Azure Static Web Apps Docs](https://docs.microsoft.com/azure/static-web-apps/)

### Community:
- [Azure Community](https://techcommunity.microsoft.com/t5/azure/ct-p/Azure)
- [Stack Overflow](https://stackoverflow.com/questions/tagged/azure)

### Support:
- [Azure Support](https://azure.microsoft.com/support/)
- [Create Support Ticket](https://portal.azure.com/#blade/Microsoft_Azure_Support/HelpAndSupportBlade)

---

## 🎉 Success!

Once deployed, you'll have:
- ✅ Production-ready application
- ✅ Automatic scaling
- ✅ HTTPS enabled
- ✅ Monitoring and logs
- ✅ Backup and recovery
- ✅ 99.95% uptime SLA

**Your URLs:**
- Frontend: `https://<frontend-app>.azurestaticapps.net`
- Backend: `https://<backend-app>.azurewebsites.net`

---

## 🚀 Ready to Deploy?

### Quick Start:
```powershell
# Run this command:
.\deploy-app-service.ps1

# Or for Container Apps:
.\deploy-azure.ps1
```

### Need Help?
- Read the detailed guides in this repo
- Check troubleshooting section
- Contact Azure support

**Good luck with your deployment!** 🎊
