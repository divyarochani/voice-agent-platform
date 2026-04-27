# Azure Deployment Guide - Kainskep Agent AI

Complete guide to deploy your Voice Calling Platform on Azure.

## Prerequisites

1. Azure Account with active subscription
2. Azure CLI installed: `az --version`
3. Docker Desktop installed
4. Git installed

## Architecture Overview

```
Azure Container Apps (Backend + Frontend)
├── Backend Container (FastAPI + Socket.IO)
├── Frontend Container (React/Vite)
├── Azure Cosmos DB (MongoDB API)
├── Azure Cache for Redis
├── Azure Container Registry
└── Azure Communication Services (Already configured)
```

## Step 1: Install Azure CLI

```bash
# Windows (PowerShell)
winget install -e --id Microsoft.AzureCLI

# Or download from: https://aka.ms/installazurecliwindows

# Verify installation
az --version
```

## Step 2: Login to Azure

```bash
az login
```

## Step 3: Set Variables

```bash
# Set your variables
$RESOURCE_GROUP="kainskep-rg"
$LOCATION="eastus"
$ACR_NAME="kainskepacr"
$COSMOS_ACCOUNT="kainskep-cosmos"
$REDIS_NAME="kainskep-redis"
$CONTAINER_ENV="kainskep-env"
$BACKEND_APP="kainskep-backend"
$FRONTEND_APP="kainskep-frontend"
```

## Step 4: Create Resource Group

```bash
az group create --name $RESOURCE_GROUP --location $LOCATION
```

## Step 5: Create Azure Container Registry

```bash
# Create ACR
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic

# Enable admin access
az acr update -n $ACR_NAME --admin-enabled true

# Get credentials
az acr credential show --name $ACR_NAME
```

## Step 6: Create Cosmos DB (MongoDB API)

```bash
# Create Cosmos DB account with MongoDB API
az cosmosdb create `
  --name $COSMOS_ACCOUNT `
  --resource-group $RESOURCE_GROUP `
  --kind MongoDB `
  --server-version 4.2 `
  --default-consistency-level Session

# Get connection string
az cosmosdb keys list `
  --name $COSMOS_ACCOUNT `
  --resource-group $RESOURCE_GROUP `
  --type connection-strings
```

## Step 7: Create Azure Cache for Redis

```bash
# Create Redis cache
az redis create `
  --location $LOCATION `
  --name $REDIS_NAME `
  --resource-group $RESOURCE_GROUP `
  --sku Basic `
  --vm-size c0

# Get Redis connection info
az redis show --name $REDIS_NAME --resource-group $RESOURCE_GROUP
az redis list-keys --name $REDIS_NAME --resource-group $RESOURCE_GROUP
```

## Step 8: Build and Push Docker Images

### Backend Dockerfile

Create `backend/Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium
RUN playwright install-deps chromium

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Start command
CMD ["uvicorn", "main:socket_app", "--host", "0.0.0.0", "--port", "8000"]
```

### Frontend Dockerfile

Create `frontend/Dockerfile`:

```dockerfile
FROM node:18-alpine as builder

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm ci

# Copy source
COPY . .

# Build
RUN npm run build

# Production stage
FROM nginx:alpine

# Copy built files
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx config
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

### Frontend nginx.conf

Create `frontend/nginx.conf`:

```nginx
server {
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api {
        proxy_pass http://kainskep-backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /socket.io {
        proxy_pass http://kainskep-backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

### Build and Push Images

```bash
# Login to ACR
az acr login --name $ACR_NAME

# Build and push backend
cd backend
docker build -t $ACR_NAME.azurecr.io/kainskep-backend:latest .
docker push $ACR_NAME.azurecr.io/kainskep-backend:latest

# Build and push frontend
cd ../frontend
docker build -t $ACR_NAME.azurecr.io/kainskep-frontend:latest .
docker push $ACR_NAME.azurecr.io/kainskep-frontend:latest
```

## Step 9: Create Container Apps Environment

```bash
# Install Container Apps extension
az extension add --name containerapp --upgrade

# Create environment
az containerapp env create `
  --name $CONTAINER_ENV `
  --resource-group $RESOURCE_GROUP `
  --location $LOCATION
```

## Step 10: Deploy Backend Container App

```bash
az containerapp create `
  --name $BACKEND_APP `
  --resource-group $RESOURCE_GROUP `
  --environment $CONTAINER_ENV `
  --image $ACR_NAME.azurecr.io/kainskep-backend:latest `
  --target-port 8000 `
  --ingress external `
  --registry-server $ACR_NAME.azurecr.io `
  --cpu 1.0 `
  --memory 2.0Gi `
  --min-replicas 1 `
  --max-replicas 3 `
  --env-vars `
    MONGODB_URL="<your-cosmos-connection-string>" `
    REDIS_URL="redis://<redis-name>.redis.cache.windows.net:6380?ssl=True&password=<redis-key>" `
    SECRET_KEY="<generate-random-secret>" `
    OPENAI_API_KEY="<your-openai-key>" `
    TWILIO_ACCOUNT_SID="<your-twilio-sid>" `
    TWILIO_AUTH_TOKEN="<your-twilio-token>" `
    AZURE_COMMUNICATION_CONNECTION_STRING="<your-azure-comm-string>"

# Get backend URL
az containerapp show --name $BACKEND_APP --resource-group $RESOURCE_GROUP --query properties.configuration.ingress.fqdn
```

## Step 11: Deploy Frontend Container App

```bash
# Get backend URL first
$BACKEND_URL = az containerapp show --name $BACKEND_APP --resource-group $RESOURCE_GROUP --query properties.configuration.ingress.fqdn -o tsv

az containerapp create `
  --name $FRONTEND_APP `
  --resource-group $RESOURCE_GROUP `
  --environment $CONTAINER_ENV `
  --image $ACR_NAME.azurecr.io/kainskep-frontend:latest `
  --target-port 80 `
  --ingress external `
  --registry-server $ACR_NAME.azurecr.io `
  --cpu 0.5 `
  --memory 1.0Gi `
  --min-replicas 1 `
  --max-replicas 2 `
  --env-vars `
    VITE_API_URL="https://$BACKEND_URL" `
    VITE_WS_URL="https://$BACKEND_URL"

# Get frontend URL
az containerapp show --name $FRONTEND_APP --resource-group $RESOURCE_GROUP --query properties.configuration.ingress.fqdn
```

## Step 12: Deploy Celery Worker

```bash
az containerapp create `
  --name kainskep-worker `
  --resource-group $RESOURCE_GROUP `
  --environment $CONTAINER_ENV `
  --image $ACR_NAME.azurecr.io/kainskep-backend:latest `
  --registry-server $ACR_NAME.azurecr.io `
  --cpu 0.5 `
  --memory 1.0Gi `
  --min-replicas 1 `
  --max-replicas 2 `
  --command "celery" "-A" "celery_worker" "worker" "--loglevel=info" `
  --env-vars `
    MONGODB_URL="<your-cosmos-connection-string>" `
    REDIS_URL="redis://<redis-name>.redis.cache.windows.net:6380?ssl=True&password=<redis-key>"
```

## Step 13: Configure Custom Domain (Optional)

```bash
# Add custom domain
az containerapp hostname add `
  --name $FRONTEND_APP `
  --resource-group $RESOURCE_GROUP `
  --hostname yourdomain.com

# Bind SSL certificate
az containerapp hostname bind `
  --name $FRONTEND_APP `
  --resource-group $RESOURCE_GROUP `
  --hostname yourdomain.com `
  --environment $CONTAINER_ENV `
  --validation-method CNAME
```

## Step 14: Setup Monitoring

```bash
# Enable Application Insights
az monitor app-insights component create `
  --app kainskep-insights `
  --location $LOCATION `
  --resource-group $RESOURCE_GROUP

# Get instrumentation key
az monitor app-insights component show `
  --app kainskep-insights `
  --resource-group $RESOURCE_GROUP `
  --query instrumentationKey
```

## Environment Variables Summary

### Backend Environment Variables:
```
MONGODB_URL=<cosmos-db-connection-string>
REDIS_URL=redis://<redis-name>.redis.cache.windows.net:6380?ssl=True&password=<key>
SECRET_KEY=<generate-random-secret-key>
OPENAI_API_KEY=<your-openai-api-key>
TWILIO_ACCOUNT_SID=<your-twilio-sid>
TWILIO_AUTH_TOKEN=<your-twilio-token>
TWILIO_PHONE_NUMBER=<your-twilio-phone>
AZURE_COMMUNICATION_CONNECTION_STRING=<your-azure-comm-string>
AZURE_COMMUNICATION_EMAIL_ENDPOINT=<your-email-endpoint>
APP_URL=https://<backend-app-url>
```

### Frontend Environment Variables:
```
VITE_API_URL=https://<backend-app-url>
VITE_WS_URL=https://<backend-app-url>
```

## Updating Your Application

```bash
# Rebuild and push new images
docker build -t $ACR_NAME.azurecr.io/kainskep-backend:latest .
docker push $ACR_NAME.azurecr.io/kainskep-backend:latest

# Update container app
az containerapp update `
  --name $BACKEND_APP `
  --resource-group $RESOURCE_GROUP `
  --image $ACR_NAME.azurecr.io/kainskep-backend:latest
```

## Cost Estimation

- **Container Apps**: ~$30-50/month
- **Cosmos DB (MongoDB)**: ~$25-50/month
- **Redis Cache**: ~$15-20/month
- **Container Registry**: ~$5/month
- **Total**: ~$75-125/month (basic tier)

## Troubleshooting

### Check Container Logs
```bash
az containerapp logs show --name $BACKEND_APP --resource-group $RESOURCE_GROUP --follow
```

### Check Container Status
```bash
az containerapp show --name $BACKEND_APP --resource-group $RESOURCE_GROUP
```

### Restart Container
```bash
az containerapp revision restart --name $BACKEND_APP --resource-group $RESOURCE_GROUP
```

## Security Best Practices

1. Use Azure Key Vault for secrets
2. Enable managed identity
3. Configure network security groups
4. Enable HTTPS only
5. Set up Azure Front Door for DDoS protection
6. Enable diagnostic logging

## Next Steps

1. Configure CI/CD with GitHub Actions
2. Set up staging environment
3. Configure backup policies
4. Set up monitoring alerts
5. Configure auto-scaling rules

## Support

For Azure-specific issues, check:
- Azure Portal: https://portal.azure.com
- Azure Documentation: https://docs.microsoft.com/azure
- Azure Support: https://azure.microsoft.com/support

---

**Deployment Complete!** 🎉

Your application should now be running on Azure Container Apps.
