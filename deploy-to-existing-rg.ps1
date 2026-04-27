# Deploy to Existing Azure Resource Group
# Customized deployment script for existing resource group

Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   Deploy to Existing Resource Group - Kainskep AI     ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Get existing resource groups
Write-Host "📋 Fetching your resource groups..." -ForegroundColor Yellow
$resourceGroups = az group list --query "[].{Name:name, Location:location}" -o json | ConvertFrom-Json

if ($resourceGroups.Count -eq 0) {
    Write-Host "❌ No resource groups found!" -ForegroundColor Red
    exit 1
}

Write-Host "`n📦 Available Resource Groups:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
for ($i = 0; $i -lt $resourceGroups.Count; $i++) {
    Write-Host "$($i + 1). $($resourceGroups[$i].Name) (Location: $($resourceGroups[$i].Location))" -ForegroundColor White
}
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

# Select resource group
$selection = Read-Host "`nEnter number to select resource group"
$selectedIndex = [int]$selection - 1

if ($selectedIndex -lt 0 -or $selectedIndex -ge $resourceGroups.Count) {
    Write-Host "❌ Invalid selection!" -ForegroundColor Red
    exit 1
}

$RESOURCE_GROUP = $resourceGroups[$selectedIndex].Name
$CURRENT_LOCATION = $resourceGroups[$selectedIndex].Location

Write-Host "`n✅ Selected: $RESOURCE_GROUP" -ForegroundColor Green
Write-Host "📍 Current Location: $CURRENT_LOCATION" -ForegroundColor Yellow

# Ask if user wants to change location
Write-Host "`n🌍 Available Azure Regions:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host "1. eastus (East US)" -ForegroundColor White
Write-Host "2. westus (West US)" -ForegroundColor White
Write-Host "3. centralindia (Central India)" -ForegroundColor White
Write-Host "4. southindia (South India)" -ForegroundColor White
Write-Host "5. westindia (West India)" -ForegroundColor White
Write-Host "6. southeastasia (Southeast Asia - Singapore)" -ForegroundColor White
Write-Host "7. eastasia (East Asia - Hong Kong)" -ForegroundColor White
Write-Host "8. westeurope (West Europe)" -ForegroundColor White
Write-Host "9. northeurope (North Europe)" -ForegroundColor White
Write-Host "10. Keep current location ($CURRENT_LOCATION)" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

$locationChoice = Read-Host "`nSelect region number"

$LOCATION = switch ($locationChoice) {
    "1" { "eastus" }
    "2" { "westus" }
    "3" { "centralindia" }
    "4" { "southindia" }
    "5" { "westindia" }
    "6" { "southeastasia" }
    "7" { "eastasia" }
    "8" { "westeurope" }
    "9" { "northeurope" }
    "10" { $CURRENT_LOCATION }
    default { $CURRENT_LOCATION }
}

Write-Host "`n✅ Using Location: $LOCATION" -ForegroundColor Green

# Ask for tier
Write-Host "`n💰 Select App Service Tier:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host "1. B1 (Basic) - ~`$13/month - Good for development" -ForegroundColor White
Write-Host "2. B2 (Basic) - ~`$26/month - Better performance" -ForegroundColor White
Write-Host "3. S1 (Standard) - ~`$70/month - Production ready" -ForegroundColor White
Write-Host "4. P1V2 (Premium) - ~`$73/month - Best performance" -ForegroundColor White
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

$tierChoice = Read-Host "`nSelect tier number (default: 1)"
if ([string]::IsNullOrWhiteSpace($tierChoice)) { $tierChoice = "1" }

$TIER = switch ($tierChoice) {
    "1" { "B1" }
    "2" { "B2" }
    "3" { "S1" }
    "4" { "P1V2" }
    default { "B1" }
}

Write-Host "`n✅ Using Tier: $TIER" -ForegroundColor Green

# Generate unique names
$timestamp = Get-Date -Format "yyyyMMddHHmm"
$BACKEND_APP = "kainskep-backend-$timestamp"
$FRONTEND_APP = "kainskep-frontend-$timestamp"
$WORKER_APP = "$BACKEND_APP-worker"
$COSMOS_ACCOUNT = "kainskep-cosmos-$timestamp"
$REDIS_NAME = "kainskep-redis-$timestamp"
$APP_SERVICE_PLAN = "kainskep-plan-$timestamp"

Write-Host "`n📝 Resource Names:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host "Backend App:       $BACKEND_APP" -ForegroundColor White
Write-Host "Frontend App:      $FRONTEND_APP" -ForegroundColor White
Write-Host "Worker App:        $WORKER_APP" -ForegroundColor White
Write-Host "Cosmos DB:         $COSMOS_ACCOUNT" -ForegroundColor White
Write-Host "Redis Cache:       $REDIS_NAME" -ForegroundColor White
Write-Host "App Service Plan:  $APP_SERVICE_PLAN" -ForegroundColor White
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

$confirm = Read-Host "`nProceed with deployment? (yes/no)"
if ($confirm -ne "yes" -and $confirm -ne "y") {
    Write-Host "❌ Deployment cancelled" -ForegroundColor Red
    exit 0
}

# Start deployment
Write-Host "`n🚀 Starting deployment..." -ForegroundColor Green
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

# Create App Service Plan
Write-Host "`n🏗️  Creating App Service Plan ($TIER)..." -ForegroundColor Yellow
az appservice plan create `
    --name $APP_SERVICE_PLAN `
    --resource-group $RESOURCE_GROUP `
    --location $LOCATION `
    --is-linux `
    --sku $TIER

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to create App Service Plan!" -ForegroundColor Red
    exit 1
}
Write-Host "✅ App Service Plan created" -ForegroundColor Green

# Create Cosmos DB
Write-Host "`n🗄️  Creating Cosmos DB (MongoDB API)..." -ForegroundColor Yellow
Write-Host "⏳ This will take 5-10 minutes..." -ForegroundColor Gray

az cosmosdb create `
    --name $COSMOS_ACCOUNT `
    --resource-group $RESOURCE_GROUP `
    --kind MongoDB `
    --server-version 4.2 `
    --default-consistency-level Session `
    --locations regionName=$LOCATION `
    --enable-free-tier false

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to create Cosmos DB!" -ForegroundColor Red
    exit 1
}

# Get MongoDB connection string
Write-Host "🔗 Getting MongoDB connection string..." -ForegroundColor Gray
$MONGODB_URL = az cosmosdb keys list `
    --name $COSMOS_ACCOUNT `
    --resource-group $RESOURCE_GROUP `
    --type connection-strings `
    --query "connectionStrings[0].connectionString" -o tsv

Write-Host "✅ Cosmos DB created" -ForegroundColor Green

# Create Redis Cache
Write-Host "`n🔴 Creating Redis Cache..." -ForegroundColor Yellow
Write-Host "⏳ This will take 10-15 minutes..." -ForegroundColor Gray

az redis create `
    --location $LOCATION `
    --name $REDIS_NAME `
    --resource-group $RESOURCE_GROUP `
    --sku Basic `
    --vm-size c0

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to create Redis Cache!" -ForegroundColor Red
    exit 1
}

# Get Redis connection info
Write-Host "🔗 Getting Redis connection info..." -ForegroundColor Gray
$REDIS_KEY = az redis list-keys `
    --name $REDIS_NAME `
    --resource-group $RESOURCE_GROUP `
    --query primaryKey -o tsv

$REDIS_HOST = az redis show `
    --name $REDIS_NAME `
    --resource-group $RESOURCE_GROUP `
    --query hostName -o tsv

$REDIS_URL = "redis://:$REDIS_KEY@$REDIS_HOST:6380?ssl=True"

Write-Host "✅ Redis Cache created" -ForegroundColor Green

# Create Backend Web App
Write-Host "`n🌐 Creating Backend Web App..." -ForegroundColor Yellow

az webapp create `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --plan $APP_SERVICE_PLAN `
    --runtime "PYTHON:3.11"

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to create Backend Web App!" -ForegroundColor Red
    exit 1
}

# Enable WebSocket
az webapp config set `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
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

# Add gunicorn to requirements if not present
$requirementsContent = Get-Content "backend/requirements.txt" -Raw
if ($requirementsContent -notmatch "gunicorn") {
    Add-Content -Path "backend/requirements.txt" -Value "`ngunicorn==21.2.0"
}

Write-Host "✅ Startup script created" -ForegroundColor Green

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
    --resource-group $RESOURCE_GROUP `
    --query publishingUserName -o tsv

$deployPassword = az webapp deployment list-publishing-credentials `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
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
    --resource-group $RESOURCE_GROUP `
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
    --resource-group $RESOURCE_GROUP `
    --startup-file "celery_startup.sh"

# Configure worker environment
az webapp config appsettings set `
    --name $WORKER_APP `
    --resource-group $RESOURCE_GROUP `
    --settings `
        MONGODB_URL="$MONGODB_URL" `
        REDIS_URL="$REDIS_URL" `
        OPENAI_API_KEY="$OPENAI_API_KEY" `
        TWILIO_ACCOUNT_SID="$TWILIO_ACCOUNT_SID" `
        TWILIO_AUTH_TOKEN="$TWILIO_AUTH_TOKEN" `
        SCM_DO_BUILD_DURING_DEPLOYMENT="true"

Write-Host "✅ Worker App created" -ForegroundColor Green

# Deploy worker
Write-Host "`n🚀 Deploying Worker..." -ForegroundColor Yellow

Push-Location backend

$workerDeployUser = az webapp deployment list-publishing-credentials `
    --name $WORKER_APP `
    --resource-group $RESOURCE_GROUP `
    --query publishingUserName -o tsv

$workerDeployPassword = az webapp deployment list-publishing-credentials `
    --name $WORKER_APP `
    --resource-group $RESOURCE_GROUP `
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
    --resource-group $RESOURCE_GROUP `
    --location $LOCATION

$DEPLOYMENT_TOKEN = az staticwebapp secrets list `
    --name $FRONTEND_APP `
    --resource-group $RESOURCE_GROUP `
    --query "properties.apiKey" -o tsv

Write-Host "✅ Static Web App created" -ForegroundColor Green

# Build and Deploy Frontend
Write-Host "`n🏗️  Building and deploying Frontend..." -ForegroundColor Yellow

Push-Location frontend

# Install SWA CLI if not present
if (!(Get-Command swa -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Azure Static Web Apps CLI..." -ForegroundColor Gray
    npm install -g @azure/static-web-apps-cli
}

# Get backend URL
$BACKEND_URL = az webapp show `
    --name $BACKEND_APP `
    --resource-group $RESOURCE_GROUP `
    --query "defaultHostName" -o tsv

# Create production env file
@"
VITE_API_URL=https://$BACKEND_URL
VITE_WS_URL=https://$BACKEND_URL
"@ | Out-File -FilePath .env.production -Encoding utf8

# Install and build
Write-Host "Installing frontend dependencies..." -ForegroundColor Gray
npm install

Write-Host "Building frontend..." -ForegroundColor Gray
npm run build

# Deploy to Static Web App
Write-Host "Deploying to Static Web App..." -ForegroundColor Gray
swa deploy ./dist `
    --deployment-token $DEPLOYMENT_TOKEN `
    --env production

Pop-Location

Write-Host "✅ Frontend deployed!" -ForegroundColor Green

# Get URLs
$BACKEND_URL = "https://" + (az webapp show --name $BACKEND_APP --resource-group $RESOURCE_GROUP --query "defaultHostName" -o tsv)
$FRONTEND_URL = "https://" + (az staticwebapp show --name $FRONTEND_APP --resource-group $RESOURCE_GROUP --query "defaultHostname" -o tsv)

# Enable HTTPS only
Write-Host "`n🔒 Enabling HTTPS only..." -ForegroundColor Yellow
az webapp update --name $BACKEND_APP --resource-group $RESOURCE_GROUP --https-only true
az webapp update --name $WORKER_APP --resource-group $RESOURCE_GROUP --https-only true

# Configure CORS
Write-Host "`n🌐 Configuring CORS..." -ForegroundColor Yellow
az webapp cors add --name $BACKEND_APP --resource-group $RESOURCE_GROUP --allowed-origins $FRONTEND_URL

Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║            🎉 DEPLOYMENT SUCCESSFUL! 🎉                ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Green

Write-Host "`n📋 Deployment Summary:" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host "Resource Group:    $RESOURCE_GROUP" -ForegroundColor Yellow
Write-Host "Location:          $LOCATION" -ForegroundColor Yellow
Write-Host "Tier:              $TIER" -ForegroundColor Yellow
Write-Host "" -ForegroundColor Gray
Write-Host "Frontend URL:      $FRONTEND_URL" -ForegroundColor Cyan
Write-Host "Backend URL:       $BACKEND_URL" -ForegroundColor Cyan
Write-Host "" -ForegroundColor Gray
Write-Host "Backend App:       $BACKEND_APP" -ForegroundColor White
Write-Host "Worker App:        $WORKER_APP" -ForegroundColor White
Write-Host "Frontend App:      $FRONTEND_APP" -ForegroundColor White
Write-Host "Cosmos DB:         $COSMOS_ACCOUNT" -ForegroundColor White
Write-Host "Redis Cache:       $REDIS_NAME" -ForegroundColor White
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray

Write-Host "`n📝 Next Steps:" -ForegroundColor Cyan
Write-Host "1. Visit your app: $FRONTEND_URL" -ForegroundColor Gray
Write-Host "2. Create an account and test features" -ForegroundColor Gray
Write-Host "3. Monitor logs and performance" -ForegroundColor Gray

Write-Host "`n💡 Useful Commands:" -ForegroundColor Cyan
Write-Host "View backend logs:" -ForegroundColor Gray
Write-Host "  az webapp log tail --name $BACKEND_APP --resource-group $RESOURCE_GROUP" -ForegroundColor White
Write-Host "`nView worker logs:" -ForegroundColor Gray
Write-Host "  az webapp log tail --name $WORKER_APP --resource-group $RESOURCE_GROUP" -ForegroundColor White
Write-Host "`nRestart backend:" -ForegroundColor Gray
Write-Host "  az webapp restart --name $BACKEND_APP --resource-group $RESOURCE_GROUP" -ForegroundColor White

Write-Host "`n🎊 Deployment complete! Happy coding!" -ForegroundColor Green
