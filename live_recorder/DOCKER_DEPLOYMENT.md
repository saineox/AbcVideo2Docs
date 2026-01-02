# Live Meeting Recorder - Docker Deployment Guide

## 🐳 Docker Support

The Live Meeting Recorder can be deployed using Docker for cloud environments.

---

## 📦 Quick Start with Docker

### **Option 1: Live Recorder Only**

```bash
# Build image
cd Video_Documentation_Project
docker-compose build live-recorder

# Run container
docker-compose --profile live up
```

Access at: **http://localhost:8501**

### **Option 2: All Services**

```bash
# Build all images
docker-compose build

# Run Live Recorder
docker-compose --profile live up

# Run Main App Web GUI
docker-compose --profile web up

# Run Main App CLI
docker-compose --profile cli run video-doc-cli
```

---

## 🚀 Cloud Deployment

### **Deploy to Cloud Platforms**

#### **1. AWS ECS / Fargate**

```bash
# Build and push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

docker build -t live-recorder -f live_recorder/Dockerfile .
docker tag live-recorder:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/live-recorder:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/live-recorder:latest
```

#### **2. Google Cloud Run**

```bash
# Build and deploy
gcloud builds submit --tag gcr.io/<project-id>/live-recorder
gcloud run deploy live-recorder \
  --image gcr.io/<project-id>/live-recorder \
  --platform managed \
  --port 8501 \
  --allow-unauthenticated
```

#### **3. Azure Container Instances**

```bash
# Build and push
az acr build --registry <registry-name> --image live-recorder:latest -f live_recorder/Dockerfile .

# Deploy
az container create \
  --resource-group myResourceGroup \
  --name live-recorder \
  --image <registry-name>.azurecr.io/live-recorder:latest \
  --ports 8501 \
  --dns-name-label live-recorder-app
```

#### **4. DigitalOcean App Platform**

```bash
# Use docker-compose.yml or create app.yaml:
docker build -t registry.digitalocean.com/<registry-name>/live-recorder -f live_recorder/Dockerfile .
docker push registry.digitalocean.com/<registry-name>/live-recorder
```

---

## ⚙️ Configuration

### **Environment Variables**

```bash
# Streamlit Configuration
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=0.0.0.0
STREAMLIT_SERVER_HEADLESS=true

# Python
PYTHONUNBUFFERED=1

# Display (for screen recording - Linux only)
DISPLAY=:0
```

### **Volume Mounts**

```yaml
volumes:
  - ./live_recorder/recordings:/app/live_recorder/recordings  # Recordings
  - ./live_recorder/uploads:/app/live_recorder/uploads        # Uploads
  - ./outputs:/app/outputs                                     # Documents
  - ./logs:/app/logs                                           # Logs
  - ./config:/app/config                                       # Config
```

---

## 📝 Important Notes

### **Screen Recording Limitations in Docker**

⚠️ **Screen recording does NOT work in Docker containers** because:
- No access to host display
- No GUI/X11 server in container
- Designed for headless environments

**Recommendation:**
- **Use Docker for**: Video upload & processing mode
- **Use Native App for**: Live screen recording

### **Supported in Docker:**
✅ Upload MP4/AVI/MOV/MKV/TS/WEBM/FLV  
✅ Process videos to documentation  
✅ Whisper model downloads  
✅ File browser and management  
✅ All UI features  

### **Not Supported in Docker:**
❌ Live screen recording  
❌ System audio capture  
❌ Monitor selection  

---

## 🔒 Security

### **Production Deployment**

1. **Use HTTPS:**
   ```yaml
   environment:
     - STREAMLIT_SERVER_SSL_CERT_FILE=/app/certs/cert.pem
     - STREAMLIT_SERVER_SSL_KEY_FILE=/app/certs/key.pem
   ```

2. **Add Authentication:**
   - Use reverse proxy (Nginx, Caddy)
   - Add OAuth/SAML
   - Network policies

3. **Limit Access:**
   - Firewall rules
   - VPN only
   - IP whitelisting

---

## 📊 Resource Requirements

### **Minimum:**
- **CPU**: 2 cores
- **RAM**: 4 GB
- **Storage**: 10 GB

### **Recommended:**
- **CPU**: 4 cores
- **RAM**: 8 GB
- **Storage**: 50 GB

### **Processing Large Files:**
- **CPU**: 8 cores
- **RAM**: 16 GB
- **Storage**: 100 GB

---

## 🐛 Troubleshooting

### **Container won't start:**
```bash
# Check logs
docker-compose logs live-recorder

# Check status
docker ps -a

# Rebuild
docker-compose build --no-cache live-recorder
```

### **Port already in use:**
```bash
# Change port in docker-compose.yml
ports:
  - "8503:8501"  # Use 8503 instead
```

### **Permission errors:**
```bash
# Fix volume permissions
sudo chown -R $(id -u):$(id -g) live_recorder/recordings outputs logs
```

---

## 📖 Examples

### **Development:**

```bash
docker-compose --profile live up
```

### **Production:**

```bash
docker-compose --profile live up -d
```

### **With Custom Config:**

```bash
docker run -d \
  -p 8501:8501 \
  -v $(pwd)/outputs:/app/outputs \
  -v $(pwd)/config_live.json:/app/live_recorder/config_live.json \
  live-recorder
```

---

## 🔄 Updates

```bash
# Pull latest code
git pull

# Rebuild image
docker-compose build live-recorder

# Restart
docker-compose --profile live up -d --force-recreate
```

---

**For offline deployment, see: `OFFLINE_INSTALLATION.md`**
