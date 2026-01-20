# Debug Mode Guide

This guide explains how to run the ArchSync Manager in debug mode.

## Quick Start - Run Everything in Debug Mode

### Option 1: PowerShell Script (Recommended)

Run the automated startup script that kills existing processes, verifies ports, and starts both services:

```powershell
cd C:\Code2025\POC1
.\start_all.ps1
```

This will:
- ✅ Kill all processes on ports 8003 and 5173
- ✅ Verify ports are free
- ✅ Check/start MongoDB
- ✅ Start backend with debug logging in new terminal
- ✅ Start frontend with dev mode in new terminal

### Option 2: VS Code Debugger (Best for Debugging)

1. **Open VS Code** in the project root: `C:\Code2025\POC1`

2. **Press F5** or go to Run → Start Debugging

3. **Select**: `Full Stack Debug (Backend + Frontend)`

This will:
- Start backend with Python debugger attached
- Start frontend with dev server
- Allow setting breakpoints in both backend and frontend code

## Individual Service Debug Mode

### Backend Only (Debug Mode)

#### PowerShell/Command Prompt:
```powershell
cd C:\Code2025\POC1\backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload --log-level debug
```

#### VS Code Debugger:
1. Press **F5**
2. Select: **"Debug Backend (FastAPI)"**
3. Set breakpoints in Python code
4. Debug with full stack traces

**Debug Features:**
- `--reload`: Auto-restart on code changes
- `--log-level debug`: Verbose logging
- Debug all HTTP requests and responses
- Step through code with breakpoints

### Frontend Only (Debug Mode)

#### PowerShell/Command Prompt:
```powershell
cd C:\Code2025\POC1\frontend
npm run dev
```

**Debug Features:**
- Hot Module Replacement (HMR)
- React DevTools integration
- Source maps enabled
- Browser console debugging

#### Chrome DevTools:
1. Start frontend: `npm run dev`
2. Open http://localhost:5173
3. Press **F12** for DevTools
4. Use React DevTools extension
5. Set breakpoints in Sources tab

## Debug Endpoints

### Backend API Docs (Interactive)
- **URL**: http://localhost:8003/docs
- Test all endpoints with Swagger UI
- See request/response schemas
- Try out API calls

### Backend Health Check
- **URL**: http://localhost:8003/api/health
- Check database connection
- Check scheduler status

### Frontend
- **URL**: http://localhost:5173
- React app with HMR
- Full debugging in browser

## Debugging Tips

### Backend (Python)

**View Logs:**
```python
import logging
logger = logging.getLogger("archsync")
logger.debug("Debug message")
logger.info("Info message")
logger.error("Error message")
```

**Set Breakpoints in VS Code:**
1. Click left margin next to line number
2. Red dot appears
3. Run debugger (F5)
4. Execution pauses at breakpoint

**Inspect Variables:**
- Hover over variables
- Check Debug panel (Ctrl+Shift+D)
- Evaluate expressions in Debug Console

### Frontend (React/TypeScript)

**Browser Console:**
```javascript
console.log('Debug:', data);
console.error('Error:', error);
console.table(arrayData);
```

**React DevTools:**
1. Install React DevTools extension
2. Inspect component tree
3. View props and state
4. Profile performance

**Network Tab:**
- Monitor API calls
- Check request/response
- View timing information

## Common Issues

### Backend Won't Start

**Problem**: Port 8003 already in use

**Solution**:
```powershell
.\kill_ports.ps1
```

**Problem**: MongoDB authentication error

**Solution**: Recreate MongoDB container:
```bash
docker stop mongodb && docker rm mongodb
docker run -d --name mongodb -p 27017:27017 -v archsync_mongodb_data:/data/db mongo:latest --noauth
```

### Frontend Won't Start

**Problem**: Port 5173 already in use

**Solution**:
```powershell
.\kill_ports.ps1
```

**Problem**: Node modules missing

**Solution**:
```bash
cd frontend
npm install
```

### Can't Connect to Backend

**Problem**: Backend not running or crashed

**Check**:
```bash
curl http://localhost:8003/api/health
```

**Solution**: Check backend logs in terminal, restart backend

## Environment Variables

### Backend (.env)
```bash
MONGO_URL=mongodb://localhost:27017
DB_NAME=archsync_db
WEB_UI_URL=http://localhost:5173
API_URL=http://localhost:8003
SAMPLES_DIR=../samples
```

### Frontend (.env)
```bash
VITE_API_URL=http://localhost:8003
```

## Useful Commands

### Kill All Services
```powershell
.\kill_ports.ps1
```

### Start All Services (Debug)
```powershell
.\start_all.ps1
```

### Check MongoDB
```bash
docker ps | findstr mongodb
docker logs mongodb
```

### Upload Sample Data
```bash
python upload_samples.py
```

### View Backend Logs
Backend logs are shown in the terminal where you started it.

## VS Code Extensions (Recommended)

### Backend:
- Python (ms-python.python)
- Pylance (ms-python.vscode-pylance)
- Python Debugger (ms-python.debugpy)

### Frontend:
- ESLint (dbaeumer.vscode-eslint)
- Prettier (esbenp.prettier-vscode)
- React DevTools (for Chrome/Edge)

## Performance Monitoring

### Backend Performance:
- View request timing in debug logs
- Use `/api/health` to check service status
- Monitor MongoDB connections

### Frontend Performance:
- Chrome DevTools → Performance tab
- React DevTools → Profiler tab
- Network tab for API call timing

---

## Quick Reference

| Service | URL | Debug Mode | Port |
|---------|-----|------------|------|
| Backend API | http://localhost:8003 | `--log-level debug --reload` | 8003 |
| API Docs | http://localhost:8003/docs | Interactive Swagger | 8003 |
| Frontend | http://localhost:5173 | `npm run dev` (HMR) | 5173 |
| MongoDB | localhost:27017 | Docker container | 27017 |

**Happy Debugging! 🐛🔍**
