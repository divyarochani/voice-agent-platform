# Azure App Service Deployment Guide

Complete guide to deploy Kainskep Agent AI on Azure App Service.

## Azure App Service vs Container Apps

### Azure App Service:
- ✅ Simpler setup
- ✅ Direct code deployment (no Docker required)
- ✅ Built-in CI/CD with GitHub
- ✅ Lower cost for small apps
- ✅ Better for traditional web apps
- ❌ Less flexible than containers

### Container Apps:
- ✅ More flexible
- ✅ Better for microservices
- ✅ More control
- ❌ More complex setup

**For your project, App Service is perfect!** 🎯

---

## Prerequisites

1. Azure Account
2. Azure CLI installed
3. Git installed
4. Python 3.11+ and Node.js 18+

---

## Architecture

```
Azure App Service (Backend - Python)
Azure Static Web Apps (Frontend - React)
Azure Cosmos DB (MongoDB API)
Azure Cache for Redis
Azure Communication Services (Already configured)
```

---

## Step-by-Step Deployment

### Step 1: Install Azure CLI

```powershell
# Windows
winget install -e --id Microsoft.AzureCLI

# Verify
az --version
```

### Step 2: Login to Azure

```powershell
az login
```

### Step 3: Set Variables

```powershell
$RESOURCE_GROUP = "kainskep-rg"
$LOCATION = "eastus"
$BACKEND_APP = "kainskep-backend"
$FRONTEND_APP = "kainskep-frontend"
$COSMOS_ACCOUNT = "kainskep-cosmos"
$REDIS_NAME = "kainskep-redis"
$APP_SERVICE_PLAN = "kainskep-plan"
```

### Step 4: Create Resource Group

```powershell
az group create --name $RESOURCE_GROUP --location $LOCATION
```

### Step 5: Create App Service Plan

```powershell
# Create Linux App Service Plan (B1 tier - $13/month)
az appservice plan create `
    --name $APP_SERVICE_PLAN `
    --resource-group $RESOURCE_GROUP `
    --location $LOCATION `
    --is-linux `
    --sku B1

# For production, use P1V2 ($73/month) or higher:
# --sku P1V2
```

### Step 6: Create Cosmos DB (MongoDB)

```powershell
# Create Cosmos DB with MongoDB API
az cosmosdb create `
    --name $COSMOS_ACCOUNT `
    --resource-group $RESOURCE_GROUP `
    --kind MongoDB `
    --server-version 4.2 `
    --default-consistency-level Session `
    --locations regionName=$LOCATION

# Get connection string
$MONGODB_URL = az cosmosdb keys list `
    --name $COSMOS_ACCOUNT `
    --resource-group $RESOURCE_GROUP `
    --type connection-strings `
    --query "connectionStrings[0].connectionString" -o tsv

Write-Host "MongoDB URL: $MONGODB_URL"
```

### Step 7: Create Redis Cache

```powershell
# Create Redis (Basic C0 - $16/month)
az redis create `
    --location $LOCATION `
    --name $REDIS_NAME `
    --resource-group $RESOURCE_GROUP `
    --sku Basic `
    --vm-size c0

# Get Redis connection info
$REDIS_KEY = az redis list-keys `
    --name $REDIS_NAME `
    --resource-group $RESOURCE_GROUP `
    --query primaryKey -o tsv

$REDIS_HOST = az redis show `
    --name $REDIS_NAME `
    --resource-group $RESOURCE_GROUP `
    --query hostName -o tsv

$REDIS_URL = "redis://:$REDIS_KEY@$REDIS_HOST:6380?ssl=True"

Write-Host "Redis URL: $REDIS_URL"
```

### Step 8: Create Backend Web App

```powershell
# Create Web App for Python
az webapp create `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --plan $APP_SERVICE_PLAN `
    --runtime "PYTHON:3.11"

# Enable WebSocket for Socket.IO
az webapp config set `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --web-sockets-enabled true

# Set startup command
az webapp config set `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --startup-file "startup.sh"
```

### Step 9: Configure Backend Environment Variables

```powershell
# Generate secret key
$SECRET_KEY = -join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object {[char]$_})

# Prompt for credentials
$OPENAI_API_KEY = Read-Host "Enter OpenAI API Key"
$TWILIO_ACCOUNT_SID = Read-Host "Enter Twilio Account SID"
$TWILIO_AUTH_TOKEN = Read-Host "Enter Twilio Auth Token"
$TWILIO_PHONE_NUMBER = Read-Host "Enter Twilio Phone Number"
$AZURE_COMM_STRING = Read-Host "Enter Azure Communication Services Connection String"

# Set all environment variables
az webapp config appsettings set `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --settings `
        MONGODB_URL="$MONGODB_URL" `
        REDIS_URL="$REDIS_URL" `
        SECRET_KEY="$SECRET_KEY" `
        OPENAI_API_KEY="$OPENAI_API_KEY" `
        TWILIO_ACCOUNT_SID="$TWILIO_ACCOUNT_SID" `
        TWILIO_AUTH_TOKEN="$TWILIO_AUTH_TOKEN" `
        TWILIO_PHONE_NUMBER="$TWILIO_PHONE_NUMBER" `
        AZURE_COMMUNICATION_CONNECTION_STRING="$AZURE_COMM_STRING" `
        SCM_DO_BUILD_DURING_DEPLOYMENT="true" `
        WEBSITE_HTTPLOGGING_RETENTION_DAYS="7"
```

### Step 10: Deploy Backend Code

```powershell
# Navigate to backend directory
cd backend

# Initialize git if not already
git init
git add .
git commit -m "Initial commit"

# Configure deployment
az webapp deployment source config-local-git `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP

# Get deployment URL
$GIT_URL = az webapp deployment source show `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --query "repoUrl" -o tsv

# Get deployment credentials
az webapp deployment list-publishing-credentials `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP

# Add Azure remote and push
git remote add azure $GIT_URL
git push azure main

# Or deploy via ZIP
# Compress-Archive -Path * -DestinationPath deploy.zip
# az webapp deployment source config-zip --name $BACKEND_APP --resource-group $RESOURCE_GROUP --src deploy.zip

cd ..
```

### Step 11: Create Frontend Static Web App

```powershell
# Create Static Web App (Free tier available!)
az staticwebapp create `
    --name $FRONTEND_APP `
    --resource-group $RESOURCE_GROUP `
    --location $LOCATION

# Get deployment token
$DEPLOYMENT_TOKEN = az staticwebapp secrets list `
    --name $FRONTEND_APP `
    --resource-group $RESOURCE_GROUP `
    --query "properties.apiKey" -o tsv
```

### Step 12: Deploy Frontend

```powershell
cd frontend

# Install SWA CLI
npm install -g @azure/static-web-apps-cli

# Get backend URL
$BACKEND_URL = az webapp show `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --query "defaultHostName" -o tsv

# Create .env.production
@"
VITE_API_URL=https://$BACKEND_URL
VITE_WS_URL=https://$BACKEND_URL
"@ | Out-File -FilePath .env.production -Encoding utf8

# Build
npm install
npm run build

# Deploy
swa deploy ./dist `
    --deployment-token $DEPLOYMENT_TOKEN `
    --env production

cd ..
```

### Step 13: Setup Celery Worker (Background Tasks)

For Celery worker, we need a separate Web App:

```powershell
# Create worker app
az webapp create `
    --name "$BACKEND_APP-worker" `
    --resource-group $RESOURCE_GROUP `
    --plan $APP_SERVICE_PLAN `
    --runtime "PYTHON:3.11"

# Set startup command for Celery
az webapp config set `
    --name "$BACKEND_APP-worker" `
    --resource-group $RESOURCE_GROUP `
    --startup-file "celery_startup.sh"

# Copy same environment variables
az webapp config appsettings set `
    --name "$BACKEND_APP-worker" `
    --resource-group $RESOURCE_GROUP `
    --settings `
        MONGODB_URL="$MONGODB_URL" `
        REDIS_URL="$REDIS_URL" `
        OPENAI_API_KEY="$OPENAI_API_KEY" `
        TWILIO_ACCOUNT_SID="$TWILIO_ACCOUNT_SID" `
        TWILIO_AUTH_TOKEN="$TWILIO_AUTH_TOKEN"

# Deploy same code
cd backend
git remote add azure-worker (az webapp deployment source show --name "$BACKEND_APP-worker" --resource-group $RESOURCE_GROUP --query "repoUrl" -o tsv)
git push azure-worker main
cd ..
```

---

## Required Files for Deployment

### 1. backend/startup.sh

```bash
#!/bin/bash

# Install dependencies
pip install -r requirements.txt

# Install Playwright
playwright install chromium
playwright install-deps chromium

# Start Gunicorn with Uvicorn workers
gunicorn main:socket_app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 300 \
    --access-logfile - \
    --error-logfile -
```

### 2. backend/celery_startup.sh

```bash
#!/bin/bash

# Install dependencies
pip install -r requirements.txt

# Start Celery worker
celery -A celery_worker worker --loglevel=info --concurrency=2
```

### 3. backend/requirements.txt (Add Gunicorn)

Add this line to your requirements.txt:
```
gunicorn==21.2.0
```

---

## Automated Deployment Script

Let me create a PowerShell script for easy deployment:

```powershell
# Save as: deploy-app-service.ps1
# Run: .\deploy-app-service.ps1
```

---

## Get Your URLs

```powershell
# Backend URL
$BACKEND_URL = az webapp show --name $BACKEND_APP --resource-group $RESOURCE_GROUP --query "defaultHostName" -o tsv
Write-Host "Backend: https://$BACKEND_URL"

# Frontend URL
$FRONTEND_URL = az staticwebapp show --name $FRONTEND_APP --resource-group $RESOURCE_GROUP --query "defaultHostname" -o tsv
Write-Host "Frontend: https://$FRONTEND_URL"
```

---

## Configure Custom Domain (Optional)

```powershell
# Add custom domain to backend
az webapp config hostname add `
    --webapp-name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --hostname api.yourdomain.com

# Add custom domain to frontend
az staticwebapp hostname set `
    --name $FRONTEND_APP `
    --resource-group $RESOURCE_GROUP `
    --hostname www.yourdomain.com
```

---

## Monitoring and Logs

```powershell
# View backend logs
az webapp log tail --name $BACKEND_APP --resource-group $RESOURCE_GROUP

# View worker logs
az webapp log tail --name "$BACKEND_APP-worker" --resource-group $RESOURCE_GROUP

# Enable Application Insights
az monitor app-insights component create `
    --app kainskep-insights `
    --location $LOCATION `
    --resource-group $RESOURCE_GROUP `
    --application-type web

# Link to Web App
$INSTRUMENTATION_KEY = az monitor app-insights component show `
    --app kainskep-insights `
    --resource-group $RESOURCE_GROUP `
    --query instrumentationKey -o tsv

az webapp config appsettings set `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --settings APPINSIGHTS_INSTRUMENTATIONKEY="$INSTRUMENTATION_KEY"
```

---

## Scaling

```powershell
# Scale up (increase instance size)
az appservice plan update `
    --name $APP_SERVICE_PLAN `
    --resource-group $RESOURCE_GROUP `
    --sku P1V2

# Scale out (increase instance count)
az appservice plan update `
    --name $APP_SERVICE_PLAN `
    --resource-group $RESOURCE_GROUP `
    --number-of-workers 3

# Enable auto-scaling
az monitor autoscale create `
    --resource-group $RESOURCE_GROUP `
    --resource $APP_SERVICE_PLAN `
    --resource-type Microsoft.Web/serverfarms `
    --name autoscale-plan `
    --min-count 1 `
    --max-count 5 `
    --count 2

# Add CPU-based scaling rule
az monitor autoscale rule create `
    --resource-group $RESOURCE_GROUP `
    --autoscale-name autoscale-plan `
    --condition "Percentage CPU > 70 avg 5m" `
    --scale out 1
```

---

## Cost Breakdown

### Basic Tier (Development):
- App Service Plan B1: $13/month
- Cosmos DB (Serverless): $0-25/month
- Redis Basic C0: $16/month
- Static Web App: Free
- **Total: ~$29-54/month**

### Production Tier:
- App Service Plan P1V2: $73/month
- Cosmos DB (Provisioned): $25-50/month
- Redis Standard C1: $55/month
- Static Web App: Free
- Application Insights: $0-10/month
- **Total: ~$153-188/month**

---

## CI/CD with GitHub Actions

The deployment will automatically set up GitHub Actions. Just push to main branch!

```yaml
# .github/workflows/azure-webapps-python.yml
# Auto-generated by Azure
```

---

## Troubleshooting

### Backend not starting:
```powershell
# Check logs
az webapp log tail --name $BACKEND_APP --resource-group $RESOURCE_GROUP

# Check configuration
az webapp config show --name $BACKEND_APP --resource-group $RESOURCE_GROUP

# Restart app
az webapp restart --name $BACKEND_APP --resource-group $RESOURCE_GROUP
```

### WebSocket not working:
```powershell
# Ensure WebSockets are enabled
az webapp config set `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --web-sockets-enabled true
```

### Celery worker not processing:
```powershell
# Check worker logs
az webapp log tail --name "$BACKEND_APP-worker" --resource-group $RESOURCE_GROUP

# Verify Redis connection
az redis show --name $REDIS_NAME --resource-group $RESOURCE_GROUP
```

---

## Backup and Disaster Recovery

```powershell
# Enable automatic backups
az webapp config backup create `
    --resource-group $RESOURCE_GROUP `
    --webapp-name $BACKEND_APP `
    --backup-name daily-backup `
    --container-url "<storage-container-sas-url>"

# Backup Cosmos DB
az cosmosdb sql database backup `
    --account-name $COSMOS_ACCOUNT `
    --resource-group $RESOURCE_GROUP
```

---

## Security Best Practices

1. **Use Managed Identity**:
```powershell
az webapp identity assign --name $BACKEND_APP --resource-group $RESOURCE_GROUP
```

2. **Enable HTTPS Only**:
```powershell
az webapp update --name $BACKEND_APP --resource-group $RESOURCE_GROUP --https-only true
```

3. **Configure CORS**:
```powershell
az webapp cors add --name $BACKEND_APP --resource-group $RESOURCE_GROUP --allowed-origins "https://$FRONTEND_URL"
```

4. **Use Key Vault for Secrets**:
```powershell
az keyvault create --name kainskep-vault --resource-group $RESOURCE_GROUP --location $LOCATION
```

---

## Next Steps

1. ✅ Deploy application
2. ✅ Test all features
3. ✅ Configure custom domain
4. ✅ Set up monitoring
5. ✅ Configure backups
6. ✅ Enable auto-scaling
7. ✅ Set up alerts

---

## Support

- Azure App Service Docs: https://docs.microsoft.com/azure/app-service/
- Azure Support: https://azure.microsoft.com/support/
- Community: https://techcommunity.microsoft.com/

**Ready to deploy!** 🚀
