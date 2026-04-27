# Azure Deployment Script for Kainskep Agent AI
# Run this script in PowerShell to deploy to Azure

param(
    [Parameter(Mandatory=$false)]
    [string]$ResourceGroup = "kainskep-rg",
    
    [Parameter(Mandatory=$false)]
    [string]$Location = "eastus",
    
    [Parameter(Mandatory=$false)]
    [string]$AcrName = "kainskepacr"
)

Write-Host "🚀 Starting Azure Deployment..." -ForegroundColor Cyan

# Check if Azure CLI is installed
Write-Host "`n📋 Checking prerequisites..." -ForegroundColor Yellow
if (!(Get-Command az -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Azure CLI not found. Please install it first." -ForegroundColor Red
    Write-Host "Download from: https://aka.ms/installazurecliwindows" -ForegroundColor Yellow
    exit 1
}

# Check if Docker is installed
if (!(Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Docker not found. Please install Docker Desktop first." -ForegroundColor Red
    exit 1
}

Write-Host "✅ Prerequisites check passed" -ForegroundColor Green

# Login to Azure
Write-Host "`n🔐 Logging in to Azure..." -ForegroundColor Yellow
az login

# Create Resource Group
Write-Host "`n📦 Creating Resource Group..." -ForegroundColor Yellow
az group create --name $ResourceGroup --location $Location

# Create Azure Container Registry
Write-Host "`n🐳 Creating Azure Container Registry..." -ForegroundColor Yellow
az acr create --resource-group $ResourceGroup --name $AcrName --sku Basic
az acr update -n $AcrName --admin-enabled true

# Get ACR credentials
Write-Host "`n🔑 Getting ACR credentials..." -ForegroundColor Yellow
$acrCreds = az acr credential show --name $AcrName | ConvertFrom-Json
$acrUsername = $acrCreds.username
$acrPassword = $acrCreds.passwords[0].value

# Login to ACR
Write-Host "`n🔐 Logging in to Container Registry..." -ForegroundColor Yellow
az acr login --name $AcrName

# Create Cosmos DB
Write-Host "`n🗄️  Creating Cosmos DB (MongoDB API)..." -ForegroundColor Yellow
Write-Host "⏳ This may take 5-10 minutes..." -ForegroundColor Gray
az cosmosdb create `
    --name "$ResourceGroup-cosmos" `
    --resource-group $ResourceGroup `
    --kind MongoDB `
    --server-version 4.2 `
    --default-consistency-level Session

# Get Cosmos DB connection string
$cosmosConnString = (az cosmosdb keys list `
    --name "$ResourceGroup-cosmos" `
    --resource-group $ResourceGroup `
    --type connection-strings `
    --query "connectionStrings[0].connectionString" -o tsv)

# Create Redis Cache
Write-Host "`n🔴 Creating Redis Cache..." -ForegroundColor Yellow
Write-Host "⏳ This may take 10-15 minutes..." -ForegroundColor Gray
az redis create `
    --location $Location `
    --name "$ResourceGroup-redis" `
    --resource-group $ResourceGroup `
    --sku Basic `
    --vm-size c0

# Get Redis connection info
$redisKey = (az redis list-keys --name "$ResourceGroup-redis" --resource-group $ResourceGroup --query primaryKey -o tsv)
$redisHost = (az redis show --name "$ResourceGroup-redis" --resource-group $ResourceGroup --query hostName -o tsv)
$redisConnString = "redis://:$redisKey@$redisHost:6380?ssl=True"

# Build and push Docker images
Write-Host "`n🏗️  Building Docker images..." -ForegroundColor Yellow

Write-Host "Building backend image..." -ForegroundColor Gray
Set-Location backend
docker build -t "$AcrName.azurecr.io/kainskep-backend:latest" .
docker push "$AcrName.azurecr.io/kainskep-backend:latest"

Write-Host "Building frontend image..." -ForegroundColor Gray
Set-Location ../frontend
docker build -t "$AcrName.azurecr.io/kainskep-frontend:latest" .
docker push "$AcrName.azurecr.io/kainskep-frontend:latest"

Set-Location ..

# Create Container Apps Environment
Write-Host "`n🌐 Creating Container Apps Environment..." -ForegroundColor Yellow
az extension add --name containerapp --upgrade
az containerapp env create `
    --name "$ResourceGroup-env" `
    --resource-group $ResourceGroup `
    --location $Location

# Prompt for required secrets
Write-Host "`n🔐 Please provide the following credentials:" -ForegroundColor Yellow
$openaiKey = Read-Host "Enter your OpenAI API Key"
$twilioSid = Read-Host "Enter your Twilio Account SID"
$twilioToken = Read-Host "Enter your Twilio Auth Token"
$twilioPhone = Read-Host "Enter your Twilio Phone Number"
$azureCommString = Read-Host "Enter your Azure Communication Services Connection String"
$secretKey = -join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object {[char]$_})

# Deploy Backend
Write-Host "`n🚀 Deploying Backend..." -ForegroundColor Yellow
az containerapp create `
    --name kainskep-backend `
    --resource-group $ResourceGroup `
    --environment "$ResourceGroup-env" `
    --image "$AcrName.azurecr.io/kainskep-backend:latest" `
    --target-port 8000 `
    --ingress external `
    --registry-server "$AcrName.azurecr.io" `
    --registry-username $acrUsername `
    --registry-password $acrPassword `
    --cpu 1.0 `
    --memory 2.0Gi `
    --min-replicas 1 `
    --max-replicas 3 `
    --env-vars `
        "MONGODB_URL=$cosmosConnString" `
        "REDIS_URL=$redisConnString" `
        "SECRET_KEY=$secretKey" `
        "OPENAI_API_KEY=$openaiKey" `
        "TWILIO_ACCOUNT_SID=$twilioSid" `
        "TWILIO_AUTH_TOKEN=$twilioToken" `
        "TWILIO_PHONE_NUMBER=$twilioPhone" `
        "AZURE_COMMUNICATION_CONNECTION_STRING=$azureCommString"

# Get backend URL
$backendUrl = (az containerapp show --name kainskep-backend --resource-group $ResourceGroup --query properties.configuration.ingress.fqdn -o tsv)
Write-Host "✅ Backend deployed at: https://$backendUrl" -ForegroundColor Green

# Deploy Celery Worker
Write-Host "`n🚀 Deploying Celery Worker..." -ForegroundColor Yellow
az containerapp create `
    --name kainskep-worker `
    --resource-group $ResourceGroup `
    --environment "$ResourceGroup-env" `
    --image "$AcrName.azurecr.io/kainskep-backend:latest" `
    --registry-server "$AcrName.azurecr.io" `
    --registry-username $acrUsername `
    --registry-password $acrPassword `
    --cpu 0.5 `
    --memory 1.0Gi `
    --min-replicas 1 `
    --max-replicas 2 `
    --command "celery" "-A" "celery_worker" "worker" "--loglevel=info" `
    --env-vars `
        "MONGODB_URL=$cosmosConnString" `
        "REDIS_URL=$redisConnString" `
        "OPENAI_API_KEY=$openaiKey" `
        "TWILIO_ACCOUNT_SID=$twilioSid" `
        "TWILIO_AUTH_TOKEN=$twilioToken"

# Deploy Frontend
Write-Host "`n🚀 Deploying Frontend..." -ForegroundColor Yellow
az containerapp create `
    --name kainskep-frontend `
    --resource-group $ResourceGroup `
    --environment "$ResourceGroup-env" `
    --image "$AcrName.azurecr.io/kainskep-frontend:latest" `
    --target-port 80 `
    --ingress external `
    --registry-server "$AcrName.azurecr.io" `
    --registry-username $acrUsername `
    --registry-password $acrPassword `
    --cpu 0.5 `
    --memory 1.0Gi `
    --min-replicas 1 `
    --max-replicas 2 `
    --env-vars `
        "VITE_API_URL=https://$backendUrl" `
        "VITE_WS_URL=https://$backendUrl" `
        "BACKEND_URL=https://$backendUrl"

# Get frontend URL
$frontendUrl = (az containerapp show --name kainskep-frontend --resource-group $ResourceGroup --query properties.configuration.ingress.fqdn -o tsv)

Write-Host "`n✅ Deployment Complete!" -ForegroundColor Green
Write-Host "`n📋 Deployment Summary:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host "Frontend URL:  https://$frontendUrl" -ForegroundColor Yellow
Write-Host "Backend URL:   https://$backendUrl" -ForegroundColor Yellow
Write-Host "Resource Group: $ResourceGroup" -ForegroundColor Yellow
Write-Host "Location:      $Location" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

Write-Host "`n🎉 Your application is now live!" -ForegroundColor Green
Write-Host "Visit: https://$frontendUrl" -ForegroundColor Cyan

Write-Host "`n📝 Next Steps:" -ForegroundColor Yellow
Write-Host "1. Configure your custom domain (optional)" -ForegroundColor Gray
Write-Host "2. Set up monitoring and alerts" -ForegroundColor Gray
Write-Host "3. Configure backup policies" -ForegroundColor Gray
Write-Host "4. Review security settings" -ForegroundColor Gray

Write-Host "`n💡 To view logs:" -ForegroundColor Yellow
Write-Host "az containerapp logs show --name kainskep-backend --resource-group $ResourceGroup --follow" -ForegroundColor Gray
