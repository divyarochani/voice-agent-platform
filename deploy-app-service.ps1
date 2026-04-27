# Azure App Service Deployment Script
# Automated deployment for Kainskep Agent AI

param(
    [Parameter(Mandatory=$false)]
    [string]$ResourceGroup = "kainskep-rg",
    
    [Parameter(Mandatory=$false)]
    [string]$Location = "eastus",
    
    [Parameter(Mandatory=$false)]
    [string]$Tier = "B1"  # B1 for dev, P1V2 for production
)

Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   Azure App Service Deployment - Kainskep Agent AI    ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Variables
$BACKEND_APP = "kainskep-backend-$(Get-Random -Maximum 9999)"
$FRONTEND_APP = "kainskep-frontend-$(Get-Random -Maximum 9999)"
$WORKER_APP = "$BACKEND_APP-worker"
$COSMOS_ACCOUNT = "kainskep-cosmos-$(Get-Random -Maximum 9999)"
$REDIS_NAME = "kainskep-redis-$(Get-Random -Maximum 9999)"
$APP_SERVICE_PLAN = "kainskep-plan"

# Check prerequisites
Write-Host "📋 Checking prerequisites..." -ForegroundColor Yellow

if (!(Get-Command az -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Azure CLI not found!" -ForegroundColor Red
    Write-Host "Download from: https://aka.ms/installazurecliwindows" -ForegroundColor Yellow
    exit 1
}

if (!(Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Git not found!" -ForegroundColor Red
    exit 1
}

if (!(Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Python not found!" -ForegroundColor Red
    exit 1
}

if (!(Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Node.js not found!" -ForegroundColor Red
    exit 1
}

Write-Host "✅ All prerequisites met!" -ForegroundColor Green

# Login to Azure
Write-Host "`n🔐 Logging in to Azure..." -ForegroundColor Yellow
az login
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Azure login failed!" -ForegroundColor Red
    exit 1
}

# Create Resource Group
Write-Host "`n📦 Creating Resource Group..." -ForegroundColor Yellow
az group create --name $ResourceGroup --location $Location
Write-Host "✅ Resource Group created: $ResourceGroup" -ForegroundColor Green

# Create App Service Plan
Write-Host "`n🏗️  Creating App Service Plan ($Tier)..." -ForegroundColor Yellow
az appservice plan create `
    --name $APP_SERVICE_PLAN `
    --resource-group $ResourceGroup `
    --location $Location `
    --is-linux `
    --sku $Tier

Write-Host "✅ App Service Plan created" -ForegroundColor Green

# Create Cosmos DB
Write-Host "`n🗄️  Creating Cosmos DB (MongoDB API)..." -ForegroundColor Yellow
Write-Host "⏳ This will take 5-10 minutes..." -ForegroundColor Gray

az cosmosdb create `
    --name $COSMOS_ACCOUNT `
    --resource-group $ResourceGroup `
    --kind MongoDB `
    --server-version 4.2 `
    --default-consistency-level Session `
    --locations regionName=$Location `
    --enable-free-tier false

# Get MongoDB connection string
Write-Host "🔗 Getting MongoDB connection string..." -ForegroundColor Gray
$MONGODB_URL = az cosmosdb keys list `
    --name $COSMOS_ACCOUNT `
    --resource-group $ResourceGroup `
    --type connection-strings `
    --query "connectionStrings[0].connectionString" -o tsv

Write-Host "✅ Cosmos DB created" -ForegroundColor Green

# Create Redis Cache
Write-Host "`n🔴 Creating Redis Cache..." -ForegroundColor Yellow
Write-Host "⏳ This will take 10-15 minutes..." -ForegroundColor Gray

az redis create `
    --location $Location `
    --name $REDIS_NAME `
    --resource-group $ResourceGroup `
    --sku Basic `
    --vm-size c0

# Get Redis connection info
Write-Host "🔗 Getting Redis connection info..." -ForegroundColor Gray
$REDIS_KEY = az redis list-keys `
    --name $REDIS_NAME `
    --resource-group $ResourceGroup `
    --query primaryKey -o tsv

$REDIS_HOST = az redis show `
    --name $REDIS_NAME `
    --resource-group $ResourceGroup `
    --query hostName -o tsv

$REDIS_URL = "redis://:$REDIS_KEY@$REDIS_HOST:6380?ssl=True"

Write-Host "✅ Redis Cache created" -ForegroundColor Green

# Create Backend Web App
Write-Host "`n🌐 Creating Backend Web App..." -ForegroundColor Yellow

az webapp create `
    --name $BACKEND_APP `
    --resource-group $ResourceGroup `
    --plan $APP_SERVICE_PLAN `
    --runtime "PYTHON:3.11"

# Enable WebSocket
az webapp config set `
    --name $BACKEND_APP `
    --resource-group $ResourceGroup `
    --web-sockets-enabled true `
    --startup-file "startup.sh"

Write-Host "✅ Backend Web App created: $BACKEND_APP" -ForegroundColor Green

# Get credentials
Write-Host "`n🔐 Please provide your credentials:" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

$OPENAI_API_KEY = Read-Host "OpenAI API Key"
$TWILIO_ACCOUNT_SID = Read-Host "Twilio Account SID"
$TWILIO_AUTH_TOKEN = Read-Host "Twilio Auth Token"
$TWILIO_PHONE_NUMBER = Read-Host "Twilio Phone Number (e.g., +1234567890)"
$AZURE_COMM_STRING = Read-Host "Azure Communication Services Connection String"

# Generate secret key
$SECRET_KEY = -join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object {[char]$_})

# Configure Backend Environment Variables
Write-Host "`n⚙️  Configuring Backend environment variables..." -ForegroundColor Yellow

az webapp config appsettings set `
    --name $BACKEND_APP `
    --resource-group $ResourceGroup `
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
        WEBSITE_HTTPLOGGING_RETENTION_DAYS="7" `
        PYTHONUNBUFFERED="1"

Write-Host "✅ Environment variables configured" -ForegroundColor Green

# Create startup.sh for backend
Write-Host "`n📝 Creating startup script..." -ForegroundColor Yellow

$startupScript = @"
#!/bin/bash
echo "Installing dependencies..."
pip install -r requirements.txt
pip install gunicorn

echo "Installing Playwright..."
playwright install chromium
playwright install-deps chromium

echo "Starting application..."
gunicorn main:socket_app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 300 \
    --access-logfile - \
    --error-logfile -
"@

Set-Content -Path "backend/startup.sh" -Value $startupScript -Encoding UTF8
Write-Host "✅ Startup script created" -ForegroundColor Green

# Add gunicorn to requirements
Write-Host "`n📦 Adding gunicorn to requirements..." -ForegroundColor Yellow
Add-Content -Path "backend/requirements.txt" -Value "`ngunicorn==21.2.0"

# Deploy Backend
Write-Host "`n🚀 Deploying Backend code..." -ForegroundColor Yellow
Write-Host "⏳ This may take 5-10 minutes..." -ForegroundColor Gray

Push-Location backend

# Initialize git if needed
if (!(Test-Path .git)) {
    git init
    git add .
    git commit -m "Initial commit"
}

# Get deployment credentials
$deployUser = az webapp deployment list-publishing-credentials `
    --name $BACKEND_APP `
    --resource-group $ResourceGroup `
    --query publishingUserName -o tsv

$deployPassword = az webapp deployment list-publishing-credentials `
    --name $BACKEND_APP `
    --resource-group $ResourceGroup `
    --query publishingPassword -o tsv

$gitUrl = "https://${deployUser}:${deployPassword}@${BACKEND_APP}.scm.azurewebsites.net/${BACKEND_APP}.git"

# Deploy via git
git remote remove azure 2>$null
git remote add azure $gitUrl
git push azure main --force

Pop-Location

Write-Host "✅ Backend deployed!" -ForegroundColor Green

# Create Worker App
Write-Host "`n👷 Creating Celery Worker App..." -ForegroundColor Yellow

az webapp create `
    --name $WORKER_APP `
    --resource-group $ResourceGroup `
    --plan $APP_SERVICE_PLAN `
    --runtime "PYTHON:3.11"

# Create celery startup script
$celeryStartup = @"
#!/bin/bash
echo "Installing dependencies..."
pip install -r requirements.txt

echo "Starting Celery worker..."
celery -A celery_worker worker --loglevel=info --concurrency=2
"@

Set-Content -Path "backend/celery_startup.sh" -Value $celeryStartup -Encoding UTF8

az webapp config set `
    --name $WORKER_APP `
    --resource-group $ResourceGroup `
    --startup-file "celery_startup.sh"

# Configure worker environment
az webapp config appsettings set `
    --name $WORKER_APP `
    --resource-group $ResourceGroup `
    --settings `
        MONGODB_URL="$MONGODB_URL" `
        REDIS_URL="$REDIS_URL" `
        OPENAI_API_KEY="$OPENAI_API_KEY" `
        TWILIO_ACCOUNT_SID="$TWILIO_ACCOUNT_SID" `
        TWILIO_AUTH_TOKEN="$TWILIO_AUTH_TOKEN" `
        SCM_DO_BUILD_DURING_DEPLOYMENT="true"

Write-Host "✅ Worker App created" -ForegroundColor Green

# Deploy worker (same code)
Write-Host "`n🚀 Deploying Worker..." -ForegroundColor Yellow

Push-Location backend

$workerDeployUser = az webapp deployment list-publishing-credentials `
    --name $WORKER_APP `
    --resource-group $ResourceGroup `
    --query publishingUserName -o tsv

$workerDeployPassword = az webapp deployment list-publishing-credentials `
    --name $WORKER_APP `
    --resource-group $ResourceGroup `
    --query publishingPassword -o tsv

$workerGitUrl = "https://${workerDeployUser}:${workerDeployPassword}@${WORKER_APP}.scm.azurewebsites.net/${WORKER_APP}.git"

git remote remove azure-worker 2>$null
git remote add azure-worker $workerGitUrl
git push azure-worker main --force

Pop-Location

Write-Host "✅ Worker deployed!" -ForegroundColor Green

# Create Static Web App for Frontend
Write-Host "`n🌐 Creating Frontend Static Web App..." -ForegroundColor Yellow

az staticwebapp create `
    --name $FRONTEND_APP `
    --resource-group $ResourceGroup `
    --location $Location

$DEPLOYMENT_TOKEN = az staticwebapp secrets list `
    --name $FRONTEND_APP `
    --resource-group $ResourceGroup `
    --query "properties.apiKey" -o tsv

Write-Host "✅ Static Web App created" -ForegroundColor Green

# Build and Deploy Frontend
Write-Host "`n🏗️  Building and deploying Frontend..." -ForegroundColor Yellow

Push-Location frontend

# Install SWA CLI
npm install -g @azure/static-web-apps-cli

# Get backend URL
$BACKEND_URL = az webapp show `
    --name $BACKEND_APP `
    --resource-group $ResourceGroup `
    --query "defaultHostName" -o tsv

# Create production env file
@"
VITE_API_URL=https://$BACKEND_URL
VITE_WS_URL=https://$BACKEND_URL
"@ | Out-File -FilePath .env.production -Encoding utf8

# Install and build
npm install
npm run build

# Deploy to Static Web App
swa deploy ./dist `
    --deployment-token $DEPLOYMENT_TOKEN `
    --env production

Pop-Location

Write-Host "✅ Frontend deployed!" -ForegroundColor Green

# Get URLs
$BACKEND_URL = "https://" + (az webapp show --name $BACKEND_APP --resource-group $ResourceGroup --query "defaultHostName" -o tsv)
$FRONTEND_URL = "https://" + (az staticwebapp show --name $FRONTEND_APP --resource-group $ResourceGroup --query "defaultHostname" -o tsv)

# Enable HTTPS only
Write-Host "`n🔒 Enabling HTTPS only..." -ForegroundColor Yellow
az webapp update --name $BACKEND_APP --resource-group $ResourceGroup --https-only true
az webapp update --name $WORKER_APP --resource-group $ResourceGroup --https-only true

# Configure CORS
Write-Host "`n🌐 Configuring CORS..." -ForegroundColor Yellow
az webapp cors add --name $BACKEND_APP --resource-group $ResourceGroup --allowed-origins $FRONTEND_URL

Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║            🎉 DEPLOYMENT SUCCESSFUL! 🎉                ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Green

Write-Host "`n📋 Deployment Summary:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host "Frontend URL:      $FRONTEND_URL" -ForegroundColor Yellow
Write-Host "Backend URL:       $BACKEND_URL" -ForegroundColor Yellow
Write-Host "Resource Group:    $ResourceGroup" -ForegroundColor Yellow
Write-Host "Location:          $Location" -ForegroundColor Yellow
Write-Host "Backend App:       $BACKEND_APP" -ForegroundColor Yellow
Write-Host "Worker App:        $WORKER_APP" -ForegroundColor Yellow
Write-Host "Frontend App:      $FRONTEND_APP" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

Write-Host "`n📝 Next Steps:" -ForegroundColor Cyan
Write-Host "1. Visit your app: $FRONTEND_URL" -ForegroundColor Gray
Write-Host "2. Create an account and test features" -ForegroundColor Gray
Write-Host "3. Configure custom domain (optional)" -ForegroundColor Gray
Write-Host "4. Set up monitoring and alerts" -ForegroundColor Gray

Write-Host "`n💡 Useful Commands:" -ForegroundColor Cyan
Write-Host "View backend logs:" -ForegroundColor Gray
Write-Host "  az webapp log tail --name $BACKEND_APP --resource-group $ResourceGroup" -ForegroundColor White
Write-Host "`nView worker logs:" -ForegroundColor Gray
Write-Host "  az webapp log tail --name $WORKER_APP --resource-group $ResourceGroup" -ForegroundColor White
Write-Host "`nRestart backend:" -ForegroundColor Gray
Write-Host "  az webapp restart --name $BACKEND_APP --resource-group $ResourceGroup" -ForegroundColor White

Write-Host "`n💰 Estimated Monthly Cost:" -ForegroundColor Cyan
if ($Tier -eq "B1") {
    Write-Host "  App Service Plan (B1): ~`$13/month" -ForegroundColor Gray
    Write-Host "  Cosmos DB: ~`$25/month" -ForegroundColor Gray
    Write-Host "  Redis Cache: ~`$16/month" -ForegroundColor Gray
    Write-Host "  Static Web App: Free" -ForegroundColor Gray
    Write-Host "  Total: ~`$54/month" -ForegroundColor Yellow
} else {
    Write-Host "  App Service Plan (P1V2): ~`$73/month" -ForegroundColor Gray
    Write-Host "  Cosmos DB: ~`$50/month" -ForegroundColor Gray
    Write-Host "  Redis Cache: ~`$55/month" -ForegroundColor Gray
    Write-Host "  Static Web App: Free" -ForegroundColor Gray
    Write-Host "  Total: ~`$178/month" -ForegroundColor Yellow
}

Write-Host "`n🎊 Happy deploying!" -ForegroundColor Green
